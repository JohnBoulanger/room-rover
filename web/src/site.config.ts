export interface SiteConfig {
  readonly name: string;
  readonly tagline: string;
  readonly repoUrl: string | null;
  readonly url: string;
}

const envSiteUrl = process.env["SITE_URL"];

export const site: SiteConfig = {
  name: "ai-car",
  tagline: "A small robot car for my home.",
  repoUrl: null,
  url:
    envSiteUrl === undefined || envSiteUrl === ""
      ? "http://localhost:4321"
      : envSiteUrl,
};
