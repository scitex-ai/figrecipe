// Pin the shared SDK's terminal and PDF loaders to the assets shipped by FigRecipe.
const vendor = "/static/figrecipe/vendor/";
const paths = {
  "https://cdn.jsdelivr.net/npm/xterm@5.3.0/lib/xterm.js": "xterm/xterm.js",
  "https://cdn.jsdelivr.net/npm/xterm@5.3.0/css/xterm.css": "xterm/xterm.css",
  "https://cdn.jsdelivr.net/npm/xterm-addon-fit@0.8.0/lib/xterm-addon-fit.js":
    "xterm/xterm-addon-fit.js",
  "/static/scitex_sdk/ui/vendor/xterm/xterm.js": "xterm/xterm.js",
  "/static/scitex_sdk/ui/vendor/xterm/xterm.css": "xterm/xterm.css",
  "/static/scitex_sdk/ui/vendor/xterm/xterm-addon-fit.js": "xterm/xterm-addon-fit.js",
  "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js": "pdfjs/pdf.min.js",
  "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js":
    "pdfjs/pdf.worker.min.js",
};

export function localizeEditorAssets(source) {
  for (const [original, file] of Object.entries(paths)) {
    const local = vendor + file;
    // Pad outside the string literal to preserve existing source-map columns.
    const padding = " ".repeat(original.length - local.length);
    for (const quote of ['"', "'", "`"]) {
      source = source.replaceAll(quote + original + quote, quote + local + quote + padding);
    }
  }
  return source;
}

export function offlineEditorAssets() {
  return {
    name: "figrecipe-offline-assets",
    enforce: "pre",
    transform(code, id) {
      if (!/\.[cm]?[jt]sx?(?:\?|$)/.test(id)) return null;
      const local = localizeEditorAssets(code);
      return local === code ? null : { code: local, map: null };
    },
  };
}
