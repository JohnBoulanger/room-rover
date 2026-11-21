import { describe, expect, it } from "vitest";
import {
  isRealIsoDay,
  listFiles,
  readFrontmatter,
  toIsoDay,
} from "./content-files";

const SLUG = "[a-z0-9]+(?:-[a-z0-9]+)*";
const DEVLOG_NAME = new RegExp(`^(\\d{4}-\\d{2}-\\d{2})-${SLUG}\\.md$`);
const DECISION_NAME = new RegExp(`^(\\d{4})-${SLUG}\\.md$`);
const EXPLAINER_NAME = new RegExp(`^${SLUG}\\.md$`);

const idOf = (file: string) => file.replace(/\.md$/, "");

// Each rule collects every problem, so an empty collection passes and a
// failure lists all bad files at once.

describe("devlog files", () => {
  const files = listFiles("devlog");

  it("are named YYYY-MM-DD-slug.md with a real date", () => {
    const problems = files.flatMap((file) => {
      const day = DEVLOG_NAME.exec(file)?.[1];
      if (day === undefined) {
        return [`${file}: name does not match YYYY-MM-DD-slug.md`];
      }
      return isRealIsoDay(day) ? [] : [`${file}: ${day} is not a real date`];
    });
    expect(problems).toEqual([]);
  });

  it("have a frontmatter date equal to the date in the name", () => {
    const problems = files.flatMap((file) => {
      const nameDay = DEVLOG_NAME.exec(file)?.[1];
      const frontmatterDay = toIsoDay(readFrontmatter("devlog", file)["date"]);
      return nameDay === frontmatterDay
        ? []
        : [
            `${file}: name date ${String(nameDay)} != frontmatter date ${String(frontmatterDay)}`,
          ];
    });
    expect(problems).toEqual([]);
  });
});

describe("decision files", () => {
  const files = listFiles("decisions");
  const ids = files.map(idOf);

  it("are named NNNN-slug.md", () => {
    const problems = files
      .filter((file) => !DECISION_NAME.test(file))
      .map((file) => `${file}: name does not match NNNN-slug.md`);
    expect(problems).toEqual([]);
  });

  it("are numbered from 0001 with no gaps or duplicates", () => {
    const numbers = files.map((file) => Number(DECISION_NAME.exec(file)?.[1]));
    const expected = files.map((_, index) => index + 1);
    expect(numbers).toEqual(expected);
  });

  it("name an existing, different decision in supersededBy", () => {
    const problems = files.flatMap((file) => {
      const supersededBy = readFrontmatter("decisions", file)["supersededBy"];
      if (supersededBy === undefined) {
        return [];
      }
      if (typeof supersededBy !== "string" || !ids.includes(supersededBy)) {
        return [
          `${file}: supersededBy ${JSON.stringify(supersededBy)} does not exist`,
        ];
      }
      return supersededBy === idOf(file)
        ? [`${file}: supersededBy names itself`]
        : [];
    });
    expect(problems).toEqual([]);
  });
});

describe("explainer files", () => {
  it("are named slug.md", () => {
    const problems = listFiles("explainers")
      .filter((file) => !EXPLAINER_NAME.test(file))
      .map((file) => `${file}: name does not match slug.md`);
    expect(problems).toEqual([]);
  });
});
