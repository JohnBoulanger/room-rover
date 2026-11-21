import type { Linter } from "eslint";
import astro from "eslint-plugin-astro";
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";

const tsFiles = ["**/*.ts"];
const astroFiles = ["**/*.astro"];

const strictRulesWithoutTypes: Linter.RulesRecord = {};
for (const config of tseslint.configs.strict) {
  Object.assign(strictRulesWithoutTypes, config.rules);
}

export default defineConfig(
  {
    ignores: ["dist/", ".astro/", "node_modules/"],
  },
  {
    linterOptions: {
      noInlineConfig: true,
      reportUnusedDisableDirectives: "error",
      reportUnusedInlineConfigs: "error",
    },
    plugins: {
      "@typescript-eslint": tseslint.plugin,
    },
    rules: {
      "no-warning-comments": [
        "error",
        { terms: ["todo", "fixme", "xxx", "hack"], location: "anywhere" },
      ],
    },
  },
  {
    files: tsFiles,
    extends: [tseslint.configs.strictTypeChecked],
    languageOptions: {
      parserOptions: {
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: {
      "@typescript-eslint/ban-ts-comment": [
        "error",
        {
          "ts-expect-error": true,
          "ts-ignore": true,
          "ts-nocheck": true,
          "ts-check": false,
        },
      ],
    },
  },
  astro.configs.recommended,
  astro.configs["jsx-a11y-strict"],
  {
    files: astroFiles,
    rules: {
      ...strictRulesWithoutTypes,
      "@typescript-eslint/ban-ts-comment": [
        "error",
        {
          "ts-expect-error": true,
          "ts-ignore": true,
          "ts-nocheck": true,
          "ts-check": false,
        },
      ],
    },
  },
);
