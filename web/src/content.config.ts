import { defineCollection } from "astro:content";
import { glob } from "astro/loaders";
import { z } from "astro/zod";
import { AREAS } from "./data/areas";
import { MILESTONE_IDS } from "./data/milestones";

const nonEmpty = (max?: number) => {
  const text = z.string().trim().min(1);
  return max === undefined ? text : text.max(max);
};

const markdownIn = (folder: string) =>
  glob({
    pattern: "*.md",
    base: `./src/content/${folder}`,
    generateId: ({ entry }) => entry.replace(/\.md$/, ""),
  });

const devlog = defineCollection({
  loader: markdownIn("devlog"),
  schema: z.strictObject({
    title: nonEmpty(80),
    date: z.coerce.date(),
    summary: nonEmpty(200),
    tags: z.array(z.string().regex(/^[a-z0-9-]+$/)).default([]),
    milestone: z.enum(MILESTONE_IDS).optional(),
    hours: z.number().positive().optional(),
    draft: z.boolean().default(false),
  }),
});

const decisions = defineCollection({
  loader: markdownIn("decisions"),
  schema: z.strictObject({
    title: nonEmpty(90),
    date: z.coerce.date(),
    status: z.enum(["proposed", "accepted", "superseded"]),
    area: z.enum(AREAS),
    question: nonEmpty(200),
    decision: nonEmpty(300),
    alternatives: z
      .array(
        z.strictObject({
          option: nonEmpty(),
          rejectedBecause: nonEmpty(),
        }),
      )
      .min(1),
    supersededBy: nonEmpty().optional(),
  }),
});

const explainers = defineCollection({
  loader: markdownIn("explainers"),
  schema: z.strictObject({
    title: nonEmpty(90),
    updated: z.coerce.date(),
    area: z.enum(AREAS),
    summary: nonEmpty(200),
    questions: z.array(nonEmpty()).min(3),
    status: z.enum(["draft", "reviewed"]),
  }),
});

export const collections = { devlog, decisions, explainers };
