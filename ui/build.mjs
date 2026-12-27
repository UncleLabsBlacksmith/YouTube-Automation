import { readFileSync } from "node:fs";
import { build } from "esbuild";
import postcss from "postcss";
import tailwind from "tailwindcss";

const options = { bundle: true, minify: true, outdir: "static" };
const css = await postcss([
  tailwind({ content: ["templates/*.html", "ui/studio.js"] }),
]).process(readFileSync("ui/studio.css"), { from: "ui/studio.css" });
await build({
  ...options,
  stdin: { contents: css.css, resolveDir: "ui", loader: "css" },
  outfile: "static/studio.css",
  outdir: undefined,
  loader: { ".woff2": "file" },
});
await build({ ...options, entryPoints: ["ui/studio.js"] });
