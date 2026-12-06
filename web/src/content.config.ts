import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

const articleSchema = z.object({
  title: z.string(),
  subtitle: z.string().optional(),
  date: z.string(),
  publishedAtHkt: z.string().optional(),
  category: z.string().default('深度宏觀與買方筆記'),
  tags: z.array(z.string()).default([]),
  riskScoreAtPublish: z.number().optional(),
  riskZoneAtPublish: z.enum(['GREEN', 'YELLOW', 'RED']).optional(),
  summary: z.string(),
  readingTimeMin: z.number().default(4),
});

const briefSchema = z.object({
  title: z.string(),
  date: z.string(),
  session: z.enum(['pre_hk', 'pre_us']),
  publishedAtHkt: z.string(),
  riskScore: z.number(),
  riskZone: z.enum(['GREEN', 'YELLOW', 'RED']),
  riskZoneLabelZh: z.string(),
  defenseTipZh: z.string(),
  summary: z.string(),
});

const articles = defineCollection({
  loader: glob({ pattern: '*.md', base: '../content/articles' }),
  schema: articleSchema,
});

const articlesZhCn = defineCollection({
  loader: glob({ pattern: '*.md', base: '../content/articles/zh-cn' }),
  schema: articleSchema,
});

const articlesEn = defineCollection({
  loader: glob({ pattern: '*.md', base: '../content/articles/en' }),
  schema: articleSchema,
});

const briefs = defineCollection({
  loader: glob({ pattern: '*.md', base: '../content/briefs' }),
  schema: briefSchema,
});

const briefsZhCn = defineCollection({
  loader: glob({ pattern: '*.md', base: '../content/briefs/zh-cn' }),
  schema: briefSchema,
});

const briefsEn = defineCollection({
  loader: glob({ pattern: '*.md', base: '../content/briefs/en' }),
  schema: briefSchema,
});

export const collections = {
  articles,
  articlesZhCn,
  articlesEn,
  briefs,
  briefsZhCn,
  briefsEn,
};
