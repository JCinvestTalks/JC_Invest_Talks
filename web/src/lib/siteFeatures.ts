export const RSS_FEED_URL =
  import.meta.env.PUBLIC_RSS_FEED_URL ||
  'https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664';

export const RSS2JSON_ENDPOINT = 'https://api.rss2json.com/v1/api.json';

export const SUBSCRIBE_WEBHOOK_URL =
  import.meta.env.PUBLIC_SUBSCRIBE_WEBHOOK_URL || '';

export const GUIDE_PDF_PATH = '/guide.pdf';

export const GISCUS_CONFIG = {
  repo: 'JCinvestTalks/JC_Invest_Talks',
  repoId: import.meta.env.PUBLIC_GISCUS_REPO_ID || '',
  category: 'General',
  categoryId: import.meta.env.PUBLIC_GISCUS_CATEGORY_ID || '',
};
