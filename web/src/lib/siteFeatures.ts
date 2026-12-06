import type { Lang } from './i18n';

export const RSS_FEED_URL_ZH_HK =
  import.meta.env.PUBLIC_RSS_FEED_URL_ZH_HK ||
  'https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=zh-HK&gl=HK&ceid=HK:zh-Hant';

export const RSS_FEED_URL_ZH_CN =
  import.meta.env.PUBLIC_RSS_FEED_URL_ZH_CN ||
  'https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=zh-CN&gl=CN&ceid=CN:zh-Hans';

export const RSS_FEED_URL_EN =
  import.meta.env.PUBLIC_RSS_FEED_URL_EN ||
  import.meta.env.PUBLIC_RSS_FEED_URL ||
  'https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664';

export const RSS_FEED_URL = RSS_FEED_URL_EN;

export function getRssFeedUrl(lang: Lang): string {
  if (lang === 'zh-hk') return RSS_FEED_URL_ZH_HK;
  if (lang === 'zh-cn') return RSS_FEED_URL_ZH_CN;
  return RSS_FEED_URL_EN;
}

export const RSS2JSON_ENDPOINT = 'https://api.rss2json.com/v1/api.json';

export const SUBSCRIBE_WEBHOOK_URL =
  import.meta.env.PUBLIC_SUBSCRIBE_WEBHOOK_URL ||
  'https://script.google.com/macros/s/AKfycbxAUP3luKwP1o6JAYbKhYzzWTzC4VVbDg2ER1aB0b9aWZFvRbHgN0zMfkn4eTevTx9NLA/exec';

export const GUIDE_PDF_PATH = '/guide.pdf?v=2';

export const GISCUS_CONFIG = {
  repo: 'JCinvestTalks/JC_Invest_Talks',
  repoId: import.meta.env.PUBLIC_GISCUS_REPO_ID || 'R_kgDOWGCR2Q',
  category: 'General',
  categoryId: import.meta.env.PUBLIC_GISCUS_CATEGORY_ID || 'DIC_kwDOWGCR2c4DMxuk',
};
