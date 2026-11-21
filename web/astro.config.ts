import { defineConfig } from "astro/config";
import { site } from "./src/site.config";

export default defineConfig({
  site: site.url,
  trailingSlash: "always",
  build: {
    format: "directory",
  },
  markdown: {
    syntaxHighlight: false,
  },
  devToolbar: {
    enabled: false,
  },
});
