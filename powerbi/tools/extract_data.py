#!/usr/bin/env python3
"""
Trích dữ liệu thật từ CSDL Supabase (hoặc Postgres local) → powerbi/evidence/data.json
để vẽ ảnh evidence và kiểm đối số liệu DAX.

Cách dùng:
  - Local:  docker exec -i btl-pg psql ... (biến BTL_PG_CMD, mặc định container btl-pg)
  - Supabase: đặt biến DATABASE_URL (postgres connection string) — cần psql cài sẵn.

Mọi truy vấn dùng đúng cột bảng gốc (7 bảng 3NF) — không phụ thuộc PBI.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "evidence", "data.json")


def run_sql(sql: str) -> list[dict]:
    """Chạy SQL trả JSON (json_agg) qua psql local hoặc DATABASE_URL."""
    wrapped = f"select coalesce(json_agg(t), '[]'::json) from ({sql}) t;"
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        cmd = ["psql", db_url, "-At", "-c", wrapped]
    else:
        container = os.environ.get("BTL_PG_CONTAINER", "btl-pg")
        cmd = ["docker", "exec", container, "psql", "-U", "postgres", "-d", "mis", "-At", "-c", wrapped]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"psql lỗi: {res.stderr.strip()[:500]}\nSQL: {sql[:300]}")
    return json.loads(res.stdout.strip() or "[]")


QUERIES = {
    # --- KPI (Fact_Sales ⋈ Dim_Date ⋈ Dim_Products) ---
    "kpi": """
        select
          round(coalesce(sum(oi.quantity * oi.unit_price) filter (where o.status = 'completed'), 0)) as total_revenue,
          round(coalesce(sum(oi.quantity * oi.unit_price), 0)) as revenue_all,
          count(distinct o.order_id) filter (where o.status = 'completed') as total_orders,
          count(distinct o.order_id) as orders_all,
          coalesce(sum(oi.quantity) filter (where o.status = 'completed'), 0) as total_quantity,
          count(distinct o.customer_id) filter (where o.status = 'completed') as total_customers,
          count(distinct oi.product_id) filter (where o.status = 'completed') as products_sold
        from order_items oi join orders o using (order_id)
    """,
    "monthly": """
        select to_char(o.order_date at time zone 'Asia/Ho_Chi_Minh', 'YYYY-MM') as ym,
               count(distinct o.order_id) as orders,
               sum(oi.quantity) as quantity,
               round(sum(oi.quantity * oi.unit_price)) as revenue
        from order_items oi join orders o using (order_id)
        where o.status = 'completed'
        group by 1 order by 1
    """,
    "by_category": """
        select c.name as category, sum(oi.quantity) as quantity,
               round(sum(oi.quantity * oi.unit_price)) as revenue
        from order_items oi join orders o using (order_id)
        join products p using (product_id) join categories c using (category_id)
        where o.status = 'completed'
        group by 1 order by 3 desc
    """,
    "by_city": """
        select cu.city, count(distinct o.order_id) as orders,
               round(sum(oi.quantity * oi.unit_price)) as revenue
        from order_items oi join orders o using (order_id) join customers cu using (customer_id)
        where o.status = 'completed'
        group by 1 order by 3 desc
    """,
    "by_status": """
        select o.status, count(distinct o.order_id) as orders,
               round(sum(oi.quantity * oi.unit_price)) as revenue
        from orders o join order_items oi using (order_id)
        group by 1 order by 3 desc
    """,
    "by_employee": """
        select e.full_name as employee, e.role, count(distinct o.order_id) as orders,
               round(sum(oi.quantity * oi.unit_price)) as revenue
        from employees e join orders o using (employee_id) join order_items oi using (order_id)
        where o.status = 'completed'
        group by 1, 2 order by 4 desc
    """,
    "top_products": """
        select p.sku, p.name as product, c.name as category,
               sum(oi.quantity) as quantity,
               round(sum(oi.quantity * oi.unit_price)) as revenue
        from order_items oi join orders o using (order_id)
        join products p using (product_id) join categories c using (category_id)
        where o.status = 'completed'
        group by 1, 2, 3 order by 5 desc, 4 desc
    """,
    "low_stock": """
        select p.sku, p.name as product, p.category_id, c.name as category,
               p.stock_quantity, p.reorder_level,
               round(p.stock_quantity * p.unit_price) as stock_value
        from products p join categories c using (category_id)
        where p.is_active and p.stock_quantity <= p.reorder_level
        order by p.stock_quantity asc
    """,
    "inventory": """
        select p.sku, p.name as product, c.name as category, p.stock_quantity, p.reorder_level,
               p.unit_price, round(p.stock_quantity * p.unit_price) as inventory_value,
               case when p.is_active and p.stock_quantity <= p.reorder_level then 1 else 0 end as is_low_stock
        from products p join categories c using (category_id)
        order by inventory_value desc
    """,
    "kpi_inventory": """
        select round(sum(p.stock_quantity * p.unit_price) filter (where p.is_active), 0) as total_inventory_value,
               sum(p.stock_quantity) filter (where p.is_active) as total_stock,
               count(*) filter (where p.is_active and p.stock_quantity <= p.reorder_level) as low_stock_count,
               round(sum(p.stock_quantity * p.unit_price) filter (where p.is_active and p.stock_quantity <= p.reorder_level), 0) as low_stock_value
        from products p
    """,
    "customers": """
        with first_order as (
          select customer_id, min(order_date::date) as first_order_date,
                 min(order_date at time zone 'Asia/Ho_Chi_Minh')::date as first_order_day
          from orders group by 1
        )
        select cu.customer_id, cu.full_name as customer, cu.city, cu.phone,
               count(distinct o.order_id) filter (where o.status = 'completed') as orders,
               round(coalesce(sum(oi.quantity * oi.unit_price) filter (where o.status = 'completed'), 0)) as revenue,
               to_char(f.first_order_day, 'YYYY-MM-DD') as first_order_date
        from customers cu join first_order f using (customer_id)
        left join orders o using (customer_id)
        left join order_items oi on oi.order_id = o.order_id
        group by cu.customer_id, cu.full_name, cu.city, cu.phone, f.first_order_day
        order by revenue desc
    """,
    "new_returning_monthly": """
        with first_order as (
          select customer_id, min(order_date at time zone 'Asia/Ho_Chi_Minh')::date as first_day
          from orders where status = 'completed' group by 1
        ), monthly as (
          select distinct to_char(o.order_date at time zone 'Asia/Ho_Chi_Minh', 'YYYY-MM') as ym, o.customer_id
          from orders o where o.status = 'completed'
        )
        select m.ym,
               count(*) filter (where to_char(f.first_day, 'YYYY-MM') = m.ym) as new_customers,
               count(*) filter (where to_char(f.first_day, 'YYYY-MM') < m.ym) as returning_customers
        from monthly m join first_order f using (customer_id)
        group by 1 order by 1
    """,
    "orders_detail": """
        select o.order_id, o.order_code,
               to_char(o.order_date at time zone 'Asia/Ho_Chi_Minh', 'YYYY-MM-DD') as order_day,
               o.status as order_status, cu.full_name as customer, cu.city,
               e.full_name as employee,
               sum(oi.quantity) as quantity, round(sum(oi.quantity * oi.unit_price)) as revenue
        from orders o join customers cu using (customer_id) join employees e using (employee_id)
        join order_items oi using (order_id)
        group by o.order_id, o.order_code, o.order_date, o.status, cu.full_name, cu.city, e.full_name
        order by o.order_date desc
    """,
}


def main() -> int:
    data = {}
    for key, sql in QUERIES.items():
        data[key] = run_sql(sql)
    data["_source"] = os.environ.get("DATABASE_URL", "local-postgres (seed của database/supabase_schema_and_seed.sql)").split("@")[-1]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    k = data["kpi"][0]
    inv = data["kpi_inventory"][0]
    print(f"✔ Đã trích dữ liệu thật → {OUT}")
    print(f"  Total Revenue = {k['total_revenue']:,} ₫ | Orders = {k['total_orders']} | Qty = {k['total_quantity']} | Customers = {k['total_customers']}")
    print(f"  Inventory Value = {inv['total_inventory_value']:,} ₫ | Low stock = {inv['low_stock_count']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
