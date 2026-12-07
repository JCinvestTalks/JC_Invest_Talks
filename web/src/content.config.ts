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

const briefSchema = z
  .object({
    title: z.string(),
    subtitle: z.string().optional(),
    date: z.string(),
    session: z.enum(['pre_hk', 'pre_us', 'focus_stocks', 'global_news']).default('pre_hk'),
    publishedAtHkt: z.string(),
    riskScore: z.number().optional(),
    riskScoreAtPublish: z.number().optional(),
    riskZone: z.enum(['GREEN', 'YELLOW', 'RED']).optional(),
    riskZoneAtPublish: z.enum(['GREEN', 'YELLOW', 'RED']).optional(),
    riskZoneLabelZh: z.string().optional(),
    defenseTipZh: z.string().optional(),
    summary: z.string(),
  })
  .transform((d) => {
    const zone = d.riskZone ?? d.riskZoneAtPublish ?? 'YELLOW';
    const defaultZoneLabels: Record<'GREEN' | 'YELLOW' | 'RED', string> = {
      GREEN: '波動偏低（低壓力區間）',
      YELLOW: '中性震盪（訊號分化區間）',
      RED: '波動偏高（高壓力警戒區）',
    };
    return {
      title: d.title,
      date: d.date,
      session: d.session,
      publishedAtHkt: d.publishedAtHkt,
      riskScore: d.riskScore ?? d.riskScoreAtPublish ?? 50,
      riskZone: zone,
      riskZoneLabelZh: d.riskZoneLabelZh ?? defaultZoneLabels[zone],
      defenseTipZh:
        d.defenseTipZh ??
        '買方研究視角：跨資產訊號分化與區間震盪期間，機構買方一般較著重檢視倉位槓桿水平及匯率、利率對沖紀律。',
      summary: d.summary,
    };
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
