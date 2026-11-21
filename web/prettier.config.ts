import type { Config } from "prettier";

const config: Config = {
  plugins: ["prettier-plugin-astro"],
  endOfLine: "lf",
  overrides: [
    {
      files: "*.astro",
      options: { parser: "astro" },
    },
  ],
};

export default config;
