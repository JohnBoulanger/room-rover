import rss from "@astrojs/rss";
import type { APIRoute } from "astro";
import { getLogEntries } from "../lib/content";
import { site } from "../site.config";

export const GET: APIRoute = async (context) => {
  const entries = await getLogEntries();
  return rss({
    title: `${site.name} dev log`,
    description: site.tagline,
    site: context.site ?? site.url,
    trailingSlash: true,
    items: entries.map((entry) => ({
      title: entry.data.title,
      pubDate: entry.data.date,
      description: entry.data.summary,
      link: `/log/${entry.id}/`,
      categories: entry.data.tags,
    })),
  });
};
