import fs from 'node:fs';
import path from 'node:path';

// Chạy từ thư mục webapp/: gom dist/ thành 1 file HTML duy nhất ở thư mục gốc dự án (../index.html)
const dist = path.resolve('dist');
const out = path.resolve('..', 'index.html');
let html = fs.readFileSync(path.join(dist, 'index.html'), 'utf8');

const jsMatch = html.match(/<script[^>]*src="\/assets\/([^"]+\.js)"[^>]*><\/script>/);
const cssMatch = html.match(/<link[^>]*href="\/assets\/([^"]+\.css)"[^>]*>/);
if (!jsMatch || !cssMatch) {
  console.error('Could not find built assets in dist/index.html');
  process.exit(1);
}

const js = fs.readFileSync(path.join(dist, 'assets', jsMatch[1]), 'utf8')
  .replace(/<\/script/gi, () => '<\\/script');
const css = fs.readFileSync(path.join(dist, 'assets', cssMatch[1]), 'utf8');

// QUAN TRỌNG: dùng replacer dạng HÀM, không truyền chuỗi thay thế trực tiếp.
// Chuỗi JS minified có chứa $& và $` → nếu là chuỗi, String.replace sẽ hiểu là
// mẫu thay thế đặc biệt ($& = phần match, $` = toàn bộ phần đầu file) và chèn
// lại cả HTML vào giữa JS làm script vỡ → màn hình trắng.
html = html
  .replace(jsMatch[0], () => '')
  .replace(cssMatch[0], () => '')
  .replace(/<link rel="icon"[^>]*>/g, () => '')
  .replace('</head>', () => `<style>\n${css}\n</style>\n</head>`)
  .replace('</body>', () => `<script type="module">\n${js}\n</script>\n</body>`);

fs.writeFileSync(out, html);
const size = (fs.statSync(out).size / 1024).toFixed(0);
console.log(`Đã ghi ${path.relative(process.cwd(), out)} (${size} KB)`);
