import { MANDATORY_DISCLAIMER } from './disclaimer';

export type Lang = 'zh-hk' | 'zh-cn' | 'en';

export const LANG_META: Record<Lang, { label: string; htmlLang: string; ogLocale: string; prefix: string }> = {
  'zh-hk': { label: '繁中', htmlLang: 'zh-Hant-HK', ogLocale: 'zh_HK', prefix: '' },
  'zh-cn': { label: '简中', htmlLang: 'zh-Hans-CN', ogLocale: 'zh_CN', prefix: '/zh-cn' },
  en: { label: 'EN', htmlLang: 'en', ogLocale: 'en_US', prefix: '/en' },
};

export function localizedPath(lang: Lang, basePath: '/' | '/articles' | '/briefs' | '/about'): string {
  const prefix = LANG_META[lang].prefix;
  if (basePath === '/') {
    return prefix ? `${prefix}/` : '/';
  }
  return `${prefix}${basePath}`;
}

export function getSwitchTargets(currentPath: string): Record<Lang, string> {
  const clean = currentPath.replace(/^\/(zh-cn|en)(?=\/|$)/, '') || '/';
  const articleMatch = clean.match(/^\/articles\/([^/]+)\/?$/);
  if (articleMatch) {
    const slug = articleMatch[1];
    return {
      'zh-hk': `/articles/${slug}`,
      'zh-cn': `/zh-cn/articles/${slug}`,
      en: `/en/articles/${slug}`,
    };
  }
  const briefMatch = clean.match(/^\/briefs\/([^/]+)\/?$/);
  if (briefMatch) {
    const slug = briefMatch[1];
    return {
      'zh-hk': `/briefs/${slug}`,
      'zh-cn': `/zh-cn/briefs/${slug}`,
      en: `/en/briefs/${slug}`,
    };
  }
  const normalized =
    clean.startsWith('/about')
      ? '/about'
      : clean.startsWith('/briefs')
        ? '/briefs'
        : clean.startsWith('/articles')
          ? '/articles'
          : '/';
  return {
    'zh-hk': localizedPath('zh-hk', normalized),
    'zh-cn': localizedPath('zh-cn', normalized),
    en: localizedPath('en', normalized),
  };
}

export interface SiteCopy {
  brandName: string;
  brandTagline: string;
  defaultDescription: string;
  nav: {
    home: string;
    riskGauge: string;
    briefs: string;
    crossAsset: string;
    articles: string;
    about: string;
    mobileArticles: string;
    mobileAbout: string;
  };
  hero: {
    kicker: [string, string, string];
    headline: string;
    subheadline: string;
  };
  risk: {
    title: string;
    subtitle: string;
    updatedLabel: string;
    zones: Record<'GREEN' | 'YELLOW' | 'RED', string>;
    legend: { green: string; yellow: string; red: string };
    defenseTipLabel: string;
    defenseTips: Record<'GREEN' | 'YELLOW' | 'RED', string>;
    pillarsHeading: string;
    methodologyLink: string;
    weightLabel: string;
    pillarNames: Record<string, string>;
  };
  brief: {
    sectionTitle: string;
    sectionSubtitle: string;
    sectionDescription: string;
    viewAll: string;
    hkTitle: string;
    usTitle: string;
    sessionHk: string;
    sessionUs: string;
    riskScorePrefix: string;
    readMore: string;
    recentArchive: string;
    emptySession: string;
    archiveEyebrow: string;
    archiveTitle: string;
    archiveDescription: string;
    countUnit: string;
    originalLangBadge: string;
  };
  crossAsset: {
    title: string;
    subtitle: string;
    description: string;
    snapshotLabel: string;
    colAsset: string;
    colClose: string;
    col1d: string;
    col5d: string;
    colDate: string;
    holidayCarry: string;
    assetNames: Record<string, string>;
  };
  articles: {
    homeTitle: string;
    homeSubtitle: string;
    homeDescription: string;
    viewAll: string;
    archiveEyebrow: string;
    archiveTitle: string;
    archiveDescription: string;
    readingTime: string;
    riskAtPublish: string;
    readArticle: string;
    originalLangBadge: string;
  };
  footer: {
    subtitle: string;
    linkHome: string;
    linkArticles: string;
    linkAbout: string;
    copyright: string;
    dataSource: string;
  };
  disclaimer: string;
  features: {
    newsFeed: {
      badge: string;
      loading: string;
      fallbackItems: Array<{ title: string; link: string }>;
    };
    leadMagnet: {
      eyebrow: string;
      title: string;
      subtitle: string;
      placeholder: string;
      buttonText: string;
      privacyNote: string;
      invalidEmail: string;
      successTitle: string;
      successBody: string;
      manualDownload: string;
    };
    comments: {
      eyebrow: string;
      title: string;
      subtitle: string;
      setupNote: string;
      giscusLang: 'zh-TW' | 'zh-CN' | 'en';
    };
  };
  about: {
    pageTitle: string;
    pageDescription: string;
    eyebrow: string;
    founderHeading: string;
    founderSubheading: string;
    introLead: string;
    introBody: string;
    highlights: Array<{ tag: string; title: string; body: string }>;
    diffTitle: string;
    diffBody: string;
    uhnwTitle: string;
    uhnwItems: string[];
    missionTitle: string;
    missionPillars: Array<{ label: string; desc: string }>;
    trilingualTitle: string;
    trilingualBody: string;
    methodEyebrow: string;
    methodTitle: string;
    methodIntro: string;
    zones: Array<{ range: string; desc: string; tone: 'green' | 'yellow' | 'red' }>;
    tableHeaders: [string, string, string, string];
    pillarsTable: Array<{ name: string; weight: string; indicator: string; logic: string }>;
  };
}

export const COPY: Record<Lang, SiteCopy> = {
  'zh-hk': {
    brandName: 'JC Invest Talks',
    brandTagline: '宏觀趨勢・實業現金流・買方風控',
    defaultDescription:
      'JC Invest Talks — 結合 20 年實業進出口現金流與外匯對沖經驗、以及 20 年買方多資產配置視角的個人投資知識平台與每日市場風險溫度計。',
    nav: {
      home: '首頁',
      riskGauge: '風險溫度計',
      briefs: '盤前清單',
      crossAsset: '跨資產數據',
      articles: '深度筆記',
      about: '關於我們',
      mobileArticles: '筆記',
      mobileAbout: '關於',
    },
    hero: {
      kicker: ['20年實業進出口現金流', '外匯遠期對沖', '買方多資產配置'],
      headline: '看懂跨資產訊號，用實業現金流思維守住風險底線',
      subheadline:
        '每日追蹤全球利率、匯率、信用利差與波動率結構，將宏觀數據轉化為可執行的買方風控框架與多資產防禦筆記。',
    },
    risk: {
      title: '每日市場風險溫度計',
      subtitle: 'Daily Market Risk Indicator',
      updatedLabel: '更新時間',
      zones: {
        GREEN: '低風險進攻',
        YELLOW: '中性震盪',
        RED: '高風險防禦',
      },
      legend: {
        green: '0–35 進攻',
        yellow: '36–65 震盪',
        red: '66–100 防禦',
      },
      defenseTipLabel: '買方風控一句話提示・Buy-Side Defense Tip',
      defenseTips: {
        GREEN: '波動率受控且跨資產趨勢平穩，買方可維持核心多資產配置並嚴守紀律。',
        YELLOW: '跨資產訊號分化、市場處於區間震盪期，買方宜控制倉位槓桿並加強匯率及利率對沖紀律。',
        RED: '波動率與避險壓力同步升溫，買方宜優先確保現金流流動性、降低風險敞口並強化防禦配置。',
      },
      pillarsHeading: '五大風險維度拆解 (5-Pillar Breakdown)',
      methodologyLink: '計算方法論',
      weightLabel: '權重',
      pillarNames: {
        volatility: '波動率壓力',
        bond_stress: '債市壓力',
        credit_risk: '信用風險',
        safe_haven: '避險資金流',
        equity_trend: '股市趨勢',
      },
    },
    brief: {
      sectionTitle: '盤前必看清單',
      sectionSubtitle: 'Pre-Market Watchlist',
      sectionDescription: '每日港股 08:30 及美股 20:30 HKT 盤前速覽與過往紀錄存檔',
      viewAll: '查看全部歷史清單',
      hkTitle: '港股盤前必看',
      usTitle: '美股盤前必看',
      sessionHk: '港股盤前必看 (HKT 08:30)',
      sessionUs: '美股盤前必看 (HKT 20:30)',
      riskScorePrefix: '風險溫度計',
      readMore: '閱讀完整盤前清單',
      recentArchive: '過往紀錄',
      emptySession: '暫無最新清單，待下一個交易時段自動更新。',
      archiveEyebrow: 'Pre-Market Watchlist Archive',
      archiveTitle: '盤前必看清單歷史存檔',
      archiveDescription: '完整保留歷次港股 (HKT 08:30) 與美股 (HKT 20:30) 盤前速覽及當日風險溫度計讀數。',
      countUnit: '篇',
      originalLangBadge: '',
    },
    crossAsset: {
      title: '跨資產市場數據一覽',
      subtitle: 'Cross-Asset Market Summary',
      description: '涵蓋美股、港股、利率、匯率、黃金、加密資產及波動率共 10 項核心指標',
      snapshotLabel: '快照時間',
      colAsset: '資產類別 / 指標',
      colClose: '最新收市 / 報價',
      col1d: '單日變動 (1D)',
      col5d: '一週變動 (5D)',
      colDate: '數據日期',
      holidayCarry: '休市沿用',
      assetNames: {
        sp500: '標普500指數',
        nasdaq: '納斯達克綜合指數',
        hsi: '恒生指數',
        hstech: '恒生科技指數',
        us10y: '美國10年期國債息率',
        dxy: '美元指數 (DXY)',
        usdcnh: '美元兌離岸人民幣',
        gold: '現貨/期貨黃金',
        btc: '比特幣',
        vix: 'VIX恐慌指數',
      },
    },
    articles: {
      homeTitle: '深度宏觀與買方筆記',
      homeSubtitle: 'Deep-Dive Notes',
      homeDescription: '每週 2–3 篇，從資金流、實業成本與多資產配置角度解讀市場結構',
      viewAll: '全部筆記',
      archiveEyebrow: 'Deep-Dive Research & Buy-Side Notes',
      archiveTitle: '深度宏觀與買方筆記',
      archiveDescription: '不追逐噪音，不提供個股貼士。專注記錄利率週期、跨資產資金流、實業供應鏈現金流與買方風險管理思考。',
      readingTime: '分鐘閱讀',
      riskAtPublish: '發布時風險指數',
      readArticle: '閱讀全文',
      originalLangBadge: '',
    },
    footer: {
      subtitle: '純個人投資知識與宏觀市場觀察分享・專注多資產配置、實業現金流與風險管理教育',
      linkHome: '首頁',
      linkArticles: '深度筆記',
      linkAbout: '關於創辦人與指標方法論',
      copyright: 'JC Invest Talks. All rights reserved.',
      dataSource: '數據來源：公開市場數據 (Yahoo Finance / FRED)，僅供教育及研究參考。',
    },
    disclaimer: MANDATORY_DISCLAIMER,
    features: {
      newsFeed: {
        badge: '即時財經快訊',
        loading: '正在同步全球財經快訊...',
        fallbackItems: [
          { title: '全球焦點：留意美國 10 年期國債息率及收益率曲線 (Yield Spread) 變化', link: 'https://www.cnbc.com/finance/' },
          { title: '跨資產追蹤：美元指數 (DXY)、離岸人民幣與黃金避險資金流向', link: 'https://www.cnbc.com/markets/' },
          { title: '買方風控提示：定期檢視組合波動率及外匯遠期對沖紀律', link: 'https://www.cnbc.com/economy/' },
        ],
      },
      leadMagnet: {
        eyebrow: 'Free Educational Guide・免費教學懶人包',
        title: '免費領取《買方宏觀防禦與外匯對沖實戰懶人包 PDF》',
        subtitle:
          '濃縮 20 年實業進出口現金流與買方多資產配置心法：拆解 5 大市場風險指標、FX Forward 對沖紀律與高息週期三層防禦框架（純財經教育分享，絕無產品推銷）。',
        placeholder: '請輸入您的電郵地址 (Email)',
        buttonText: '立即領取',
        privacyNote: '僅用於發送宏觀筆記與教育資源，絕不濫發垃圾郵件，隨時可取消訂閱。',
        invalidEmail: '請輸入有效的電郵地址（例如 name@example.com）。',
        successTitle: '已為您準備好《實戰懶人包 PDF》！',
        successBody: '系統已自動開始下載，如瀏覽器未自動彈出下載視窗，請點擊下方按鈕手動下載：',
        manualDownload: '手動下載 PDF 懶人包',
      },
      comments: {
        eyebrow: 'Reader Discussion・讀者交流區',
        title: '留言與交流討論',
        subtitle: '歡迎分享您對宏觀趨勢、實業現金流或風險管理框架的看法（交流內容僅作一般知識討論，請勿發表個股買賣建議）。',
        setupNote: '討論區已預留 Giscus (GitHub Discussions) 掛載介面，設定 PUBLIC_GISCUS_REPO_ID 及 PUBLIC_GISCUS_CATEGORY_ID 後即可即時啟用。',
        giscusLang: 'zh-TW',
      },
    },
    about: {
      pageTitle: '關於 JC Invest Talks 與風險指標方法論',
      pageDescription:
        '認識 JC Invest Talks 創辦人陳紀俊 (Jacky Chan)：波士頓大學商學院畢業、20 年實業進出口與外匯對沖經驗、20 年買方多資產配置實戰。',
      eyebrow: 'About the Founder・關於創辦人',
      founderHeading: '陳紀俊 (Jacky Chan)',
      founderSubheading: 'JC Invest Talks 創辦人｜實業企業主・20 年買方多資產投資者',
      introLead:
        '中學赴美留學，畢業於波士頓大學 Questrom 商學院（Boston University, B.S. in Business Administration / Management）。大學時期已親身投入美股日內交易（Day Trading）、期權對沖（Options Hedging）、波動率管理及利潤鎖定，建立紮實的市場微觀結構觸覺。',
      introBody:
        '過去 20 多年來，一方面親身經營家族實業，業務橫跨工廠製造出口及批發進口貿易，長期實戰企業資金庫管理（Corporate Treasury）與外匯遠期對沖（FX Forward Hedging），直面匯率波動、原材料成本起伏與應收賬現金流節奏；另一方面以買方（Buy-Side）投資者身份橫跨多元資產週期，深刻理解「守住現金流底線」與「資產跨週期配置」的本質。',
      highlights: [
        {
          tag: '學術與交易起點',
          title: '波士頓大學商學院・大學起實戰期權對沖',
          body: '美國中學及波士頓大學商管學士背景，早於大學階段已實戰美股短線交易、期權對沖、波動率管理及利潤鎖定紀律。',
        },
        {
          tag: '20+ 年實業經營',
          title: '工廠出口、批發進口與外匯遠期對沖',
          body: '親手管理家族製造業出口與進口批發業務，長期處理多幣種結算、FX Forward 外匯對沖、原材料價格波動與現金流週期。',
        },
        {
          tag: '20+ 年買方多資產',
          title: '橫跨股債、實物物業與另類資產',
          body: '親身配置股票、債券、REITs、高息收益基金、實物物業（住宅、工商廈、商舖）、加密資產、NFT 及大宗商品。',
        },
      ],
      diffTitle: '買方市場參與者 vs. 傳統私人銀行銷售視角',
      diffBody:
        '與傳統賣方客戶經理（Sell-Side RM）以推銷單一金融產品為導向截然不同，JC Invest Talks 堅持 100% 站在直接市場參與者、本金投資者與實業企業主的同一陣線思考——所有分享只談真實資金流、風險回報結構與資產防禦框架，絕不推銷金融產品，亦不提供個股貼士。',
      uhnwTitle: '深刻理解企業主與高淨值家族（UHNW）核心訴求',
      uhnwItems: [
        '下行風險保護（Downside Protection）與極端市況下的資本保全',
        '跨週期現金流確定性（Cash-Flow Certainty）與多幣種流動性管理',
        '資產隔離與保障架構（Asset Shielding）及稅務與傳承效率',
        '跨行業與跨地域的策略性資源對接（Strategic Resource Connectivity）',
      ],
      missionTitle: '平台理念：以 20 年實業與多資產實戰創造真實價值',
      missionPillars: [
        { label: '資源對接', desc: '連結實業供應鏈、資本市場與跨界策略夥伴的真實洞察。' },
        { label: '做配置', desc: '以宏觀利率與跨資產相關性為核心，建立攻守兼備的多元組合思維。' },
        { label: '規劃資產', desc: '兼顧流動性、現金流回報與下行防禦，避免單一市場集中風險。' },
        { label: '長遠佈局', desc: '跳出短期噪音，以跨世代視角思考財富穩健複利與風險治理。' },
      ],
      trilingualTitle: '三語跨市場溝通能力',
      trilingualBody:
        '熟練運用粵語（地道香港商界與金融術語）、英語（國際機構與買方視角）及普通話（內地企業主與高淨值交流語境），連結香港、大灣區及海外市場觀察。',
      methodEyebrow: 'Methodology・指標方法論',
      methodTitle: '每日市場風險溫度計 (Daily Market Risk Indicator)',
      methodIntro:
        '本指標透過公開市場數據（Yahoo Finance 與美國聯儲局 FRED 資料庫）自動化計算，將跨資產壓力濃縮為 0 至 100 分的綜合風險讀數，協助讀者快速把握市場防禦或進攻的整體環境：',
      zones: [
        {
          range: '0 – 35 分｜低風險進攻',
          desc: '波動率受控、信用利差平穩且股市趨勢健康，屬於較友善的 Risk-on 環境。',
          tone: 'green',
        },
        {
          range: '36 – 65 分｜中性震盪',
          desc: '跨資產訊號出現分化（例如股強債弱或美元與黃金同升），宜控制槓桿並檢視匯率及利率風險敞口。',
          tone: 'yellow',
        },
        {
          range: '66 – 100 分｜高風險防禦',
          desc: '波動率抽升、信用利差走闊或資金湧入避險資產，買方應以流動性與資本保全為先。',
          tone: 'red',
        },
      ],
      tableHeaders: ['風險維度', '權重', '核心公開指標', '買方觀察邏輯'],
      pillarsTable: [
        {
          name: '1. 波動率壓力',
          weight: '25%',
          indicator: '^VIX（水位及5日變動）',
          logic: '衡量美股期權隱含波動及短期避險需求升溫速度。',
        },
        {
          name: '2. 債市壓力',
          weight: '20%',
          indicator: 'US 10Y (^TNX/DGS10) & 10Y-2Y',
          logic: '追蹤無風險利率急升及收益率曲線（Yield Spread）結構壓力。',
        },
        {
          name: '3. 信用風險',
          weight: '20%',
          indicator: 'HYG / LQD 比率',
          logic: '高收益債相對投資級債轉弱，往往領先反映企業融資收緊。',
        },
        {
          name: '4. 避險資金流',
          weight: '15%',
          indicator: 'DXY (DX-Y.NYB) & Gold (GC=F)',
          logic: '當美元與黃金同步走強，代表資金防禦意願顯著提高。',
        },
        {
          name: '5. 股市廣度與趨勢',
          weight: '20%',
          indicator: 'S&P 500 vs 50天/200天線',
          logic: '量度基準指數相對中期及長期趨勢均線的偏離程度。',
        },
      ],
    },
  },

  'zh-cn': {
    brandName: 'JC Invest Talks',
    brandTagline: '宏观趋势・实业现金流・买方风控',
    defaultDescription:
      'JC Invest Talks — 结合 20 年实业进出口现金流与外汇对冲经验、以及 20 年买方多资产配置视角的个人投资知识平台与每日市场风险温度计。',
    nav: {
      home: '首页',
      riskGauge: '风险温度计',
      briefs: '盘前清单',
      crossAsset: '跨资产数据',
      articles: '深度笔记',
      about: '关于我们',
      mobileArticles: '笔记',
      mobileAbout: '关于',
    },
    hero: {
      kicker: ['20年实业进出口现金流', '外汇远期对冲', '买方多资产配置'],
      headline: '看懂跨资产信号，用实业现金流思维守住风险底线',
      subheadline:
        '每日追踪全球利率、汇率、信用利差与波动率结构，将宏观数据转化为可执行的买方风控框架与多资产防御笔记。',
    },
    risk: {
      title: '每日市场风险温度计',
      subtitle: 'Daily Market Risk Indicator',
      updatedLabel: '更新时间',
      zones: {
        GREEN: '低风险进攻',
        YELLOW: '中性震荡',
        RED: '高风险防御',
      },
      legend: {
        green: '0–35 进攻',
        yellow: '36–65 震荡',
        red: '66–100 防御',
      },
      defenseTipLabel: '买方风控一句话提示・Buy-Side Defense Tip',
      defenseTips: {
        GREEN: '波动率受控且跨资产趋势平稳，买方可维持核心多资产配置并严守纪律。',
        YELLOW: '跨资产信号分化、市场处于区间震荡期，买方宜控制仓位杠杆并加强汇率及利率对冲纪律。',
        RED: '波动率与避险压力同步升温，买方宜优先确保现金流流动性、降低风险敞口并强化防御配置。',
      },
      pillarsHeading: '五大风险维度拆解 (5-Pillar Breakdown)',
      methodologyLink: '计算方法论',
      weightLabel: '权重',
      pillarNames: {
        volatility: '波动率压力',
        bond_stress: '债市压力',
        credit_risk: '信用风险',
        safe_haven: '避险资金流',
        equity_trend: '股市趋势',
      },
    },
    brief: {
      sectionTitle: '盘前必看清单',
      sectionSubtitle: 'Pre-Market Watchlist',
      sectionDescription: '每日港股 08:30 及美股 20:30 HKT 盘前速览与过往记录存档',
      viewAll: '查看全部历史清单',
      hkTitle: '港股盘前必看',
      usTitle: '美股盘前必看',
      sessionHk: '港股盘前必看 (HKT 08:30)',
      sessionUs: '美股盘前必看 (HKT 20:30)',
      riskScorePrefix: '风险温度计',
      readMore: '阅读完整盘前清单',
      recentArchive: '过往记录',
      emptySession: '暂无最新清单，待下一个交易时段自动更新。',
      archiveEyebrow: 'Pre-Market Watchlist Archive',
      archiveTitle: '盘前必看清单历史存档',
      archiveDescription: '完整保留历次港股 (HKT 08:30) 与美股 (HKT 20:30) 盘前速览及当日风险温度计读数。',
      countUnit: '篇',
      originalLangBadge: '繁体中文原文',
    },
    crossAsset: {
      title: '跨资产市场数据一览',
      subtitle: 'Cross-Asset Market Summary',
      description: '涵盖美股、港股、利率、汇率、黄金、加密资产及波动率共 10 项核心指标',
      snapshotLabel: '快照时间',
      colAsset: '资产类别 / 指标',
      colClose: '最新收盘 / 报价',
      col1d: '单日变动 (1D)',
      col5d: '一周变动 (5D)',
      colDate: '数据日期',
      holidayCarry: '休市沿用',
      assetNames: {
        sp500: '标普500指数',
        nasdaq: '纳斯达克综合指数',
        hsi: '恒生指数',
        hstech: '恒生科技指数',
        us10y: '美国10年期国债收益率',
        dxy: '美元指数 (DXY)',
        usdcnh: '美元兑离岸人民币',
        gold: '现货/期货黄金',
        btc: '比特币',
        vix: 'VIX恐慌指数',
      },
    },
    articles: {
      homeTitle: '深度宏观与买方笔记',
      homeSubtitle: 'Deep-Dive Notes',
      homeDescription: '每周 2–3 篇，从资金流、实业成本与多资产配置角度解读市场结构',
      viewAll: '全部笔记',
      archiveEyebrow: 'Deep-Dive Research & Buy-Side Notes',
      archiveTitle: '深度宏观与买方笔记',
      archiveDescription: '不追逐噪音，不提供个股贴士。专注记录利率周期、跨资产资金流、实业供应链现金流与买方风险管理思考。',
      readingTime: '分钟阅读',
      riskAtPublish: '发布时风险指数',
      readArticle: '阅读全文',
      originalLangBadge: '繁体中文原文',
    },
    footer: {
      subtitle: '纯个人投资知识与宏观市场观察分享・专注多资产配置、实业现金流与风险管理教育',
      linkHome: '首页',
      linkArticles: '深度笔记',
      linkAbout: '关于创始人与指标方法论',
      copyright: 'JC Invest Talks. All rights reserved.',
      dataSource: '数据来源：公开市场数据 (Yahoo Finance / FRED)，仅供教育及研究参考。',
    },
    disclaimer:
      '免责声明：本内容纯属个人市场观察及一般财经知识分享，并不构成任何投资、法律或税务意见，亦不构成任何证券或金融产品之买卖要约或招揽。投资涉及风险，过往表现不代表未来回报，作出任何投资决定前请咨询独立专业顾问。',
    features: {
      newsFeed: {
        badge: '实时财经快讯',
        loading: '正在同步全球财经快讯...',
        fallbackItems: [
          { title: '全球焦点：留意美国 10 年期国债收益率及收益率曲线 (Yield Spread) 变化', link: 'https://www.cnbc.com/finance/' },
          { title: '跨资产追踪：美元指数 (DXY)、离岸人民币与黄金避险资金流向', link: 'https://www.cnbc.com/markets/' },
          { title: '买方风控提示：定期检视组合波动率及外汇远期对冲纪律', link: 'https://www.cnbc.com/economy/' },
        ],
      },
      leadMagnet: {
        eyebrow: 'Free Educational Guide・免费教学手册',
        title: '免费领取《买方宏观防御与外汇对冲实战懒人包 PDF》',
        subtitle:
          '浓缩 20 年实业进出口现金流与买方多资产配置心法：拆解 5 大市场风险指标、FX Forward 对冲纪律与高息周期三层防御框架（纯财经教育分享，绝无产品推销）。',
        placeholder: '请输入您的电子邮箱 (Email)',
        buttonText: '立即领取',
        privacyNote: '仅用于发送宏观笔记与教育资源，绝不滥发垃圾邮件，随时可取消订阅。',
        invalidEmail: '请输入有效的电子邮箱地址（例如 name@example.com）。',
        successTitle: '已为您准备好《实战懒人包 PDF》！',
        successBody: '系统已自动开始下载，如浏览器未自动弹出下载窗口，请点击下方按钮手动下载：',
        manualDownload: '手动下载 PDF 懒人包',
      },
      comments: {
        eyebrow: 'Reader Discussion・读者交流区',
        title: '留言与交流讨论',
        subtitle: '欢迎分享您对宏观趋势、实业现金流或风险管理框架的看法（交流内容仅作一般知识讨论，请勿发表个股买卖建议）。',
        setupNote: '讨论区已预留 Giscus (GitHub Discussions) 挂载接口，配置 PUBLIC_GISCUS_REPO_ID 及 PUBLIC_GISCUS_CATEGORY_ID 后即可实时启用。',
        giscusLang: 'zh-CN',
      },
    },
    about: {
      pageTitle: '关于 JC Invest Talks 与风险指标方法论',
      pageDescription:
        '认识 JC Invest Talks 创始人陈纪俊 (Jacky Chan)：波士顿大学商学院毕业、20 年实业进出口与外汇对冲经验、20 年买方多资产配置实战。',
      eyebrow: 'About the Founder・关于创始人',
      founderHeading: '陈纪俊 (Jacky Chan)',
      founderSubheading: 'JC Invest Talks 创始人｜实业企业主・20 年买方多资产投资者',
      introLead:
        '中学赴美留学，毕业于波士顿大学 Questrom 商学院（Boston University, B.S. in Business Administration / Management）。大学时期即亲身投入美股日内交易（Day Trading）、期权对冲（Options Hedging）、波动率管理与利润锁定，建立扎实的市场微观结构敏感度。',
      introBody:
        '过去 20 多年来，一方面亲身经营家族实业，业务横跨工厂制造出口及批发进口贸易，长期实战企业资金库管理（Corporate Treasury）与外汇远期对冲（FX Forward Hedging），直面汇率波动、原材料成本起伏与应收账现金流节奏；另一方面以买方（Buy-Side）投资者身份穿越多元资产周期，深刻理解“守住现金流底线”与“资产跨周期配置”的底层逻辑。',
      highlights: [
        {
          tag: '学术与交易起点',
          title: '波士顿大学商学院・大学起实战期权对冲',
          body: '美国中学及波士顿大学商管学士背景，早于大学阶段已实战美股日内交易、期权对冲、波动率管理与利润锁定纪律。',
        },
        {
          tag: '20+ 年实业经营',
          title: '工厂出口、批发进口与外汇远期对冲',
          body: '亲手管理家族制造业出口与进口批发业务，长期处理多币种结算、FX Forward 外汇对冲、原材料价格波动与现金流周期。',
        },
        {
          tag: '20+ 年买方多资产',
          title: '横跨股债、实物物业与另类资产',
          body: '亲身配置股票、债券、REITs、高息收益基金、实物物业（住宅、工商厦、商铺）、加密资产、NFT 及大宗商品。',
        },
      ],
      diffTitle: '买方市场参与者 vs. 传统私人银行销售视角',
      diffBody:
        '与传统卖方客户经理（Sell-Side RM）以推销单一金融产品为导向截然不同，JC Invest Talks 坚持 100% 站在直接市场参与者、本金投资者与实业企业主的同一阵线思考——所有分享只谈真实资金流、风险回报结构与资产防御框架，绝不推销金融产品，亦不提供个股贴士。',
      uhnwTitle: '深刻理解企业主与超高净值家族（UHNW）核心诉求',
      uhnwItems: [
        '下行风险保护（Downside Protection）与极端市况下的资本保全',
        '跨周期现金流确定性（Cash-Flow Certainty）与多币种流动性管理',
        '资产隔离与保障架构（Asset Shielding）及税务与传承效率',
        '跨行业与跨地域的战略性资源对接（Strategic Resource Connectivity）',
      ],
      missionTitle: '平台理念：以 20 年实业与多资产实战创造真实价值',
      missionPillars: [
        { label: '资源对接', desc: '连接实业供应链、资本市场与跨界战略伙伴的真实洞察。' },
        { label: '做配置', desc: '以宏观利率与跨资产相关性为核心，建立攻守兼备的多元组合思维。' },
        { label: '规划资产', desc: '兼顾流动性、现金流回报与下行防御，避免单一市场集中风险。' },
        { label: '长远布局', desc: '跳出短期噪音，以跨世代视角思考财富稳健复利与风险治理。' },
      ],
      trilingualTitle: '三语跨市场沟通能力',
      trilingualBody:
        '熟练运用粤语（地道香港商界与金融术语）、英语（国际机构与买方视角）及普通话（内地企业主与高净值交流语境），连接香港、大湾区及海外市场观察。',
      methodEyebrow: 'Methodology・指标方法论',
      methodTitle: '每日市场风险温度计 (Daily Market Risk Indicator)',
      methodIntro:
        '本指标通过公开市场数据（Yahoo Finance 与美联储 FRED 数据库）自动化计算，将跨资产压力浓缩为 0 至 100 分的综合风险读数，协助读者快速把握市场防御或进攻的整体环境：',
      zones: [
        {
          range: '0 – 35 分｜低风险进攻',
          desc: '波动率受控、信用利差平稳且股市趋势健康，属于较友善的 Risk-on 环境。',
          tone: 'green',
        },
        {
          range: '36 – 65 分｜中性震荡',
          desc: '跨资产信号出现分化（例如股强债弱或美元与黄金同升），宜控制杠杆并检视汇率及利率风险敞口。',
          tone: 'yellow',
        },
        {
          range: '66 – 100 分｜高风险防御',
          desc: '波动率抽升、信用利差走阔或资金涌入避险资产，买方应以流动性与资本保全为先。',
          tone: 'red',
        },
      ],
      tableHeaders: ['风险维度', '权重', '核心公开指标', '买方观察逻辑'],
      pillarsTable: [
        {
          name: '1. 波动率压力',
          weight: '25%',
          indicator: '^VIX（水位及5日变动）',
          logic: '衡量美股期权隐含波动及短期避险需求升温速度。',
        },
        {
          name: '2. 债市压力',
          weight: '20%',
          indicator: 'US 10Y (^TNX/DGS10) & 10Y-2Y',
          logic: '追踪无风险利率急升及收益率曲线（Yield Spread）结构压力。',
        },
        {
          name: '3. 信用风险',
          weight: '20%',
          indicator: 'HYG / LQD 比率',
          logic: '高收益债相对投资级债转弱，往往领先反映企业融资收紧。',
        },
        {
          name: '4. 避险资金流',
          weight: '15%',
          indicator: 'DXY (DX-Y.NYB) & Gold (GC=F)',
          logic: '当美元与黄金同步走强，代表资金防御意愿显著提高。',
        },
        {
          name: '5. 股市广度与趋势',
          weight: '20%',
          indicator: 'S&P 500 vs 50日/200日线',
          logic: '量度基准指数相对中期及长期趋势均线的偏离程度。',
        },
      ],
    },
  },

  en: {
    brandName: 'JC Invest Talks',
    brandTagline: 'Macro Flows · Real-Economy Cash Flow · Buy-Side Risk',
    defaultDescription:
      'JC Invest Talks — Independent macro & multi-asset investment knowledge platform combining 20+ years of real-world import/export FX hedging with 20+ years of buy-side portfolio risk management.',
    nav: {
      home: 'Home',
      riskGauge: 'Risk Gauge',
      briefs: 'Watchlists',
      crossAsset: 'Cross-Asset',
      articles: 'Deep Dives',
      about: 'About',
      mobileArticles: 'Notes',
      mobileAbout: 'About',
    },
    hero: {
      kicker: ['20+ Yrs Real-Business Cash Flow', 'FX Forward Hedging', 'Buy-Side Multi-Asset'],
      headline: 'Decode Cross-Asset Signals Through a Principal Investor & Cash-Flow Lens',
      subheadline:
        'Tracking global yields, FX, credit spreads, and volatility daily—translating macro shifts into disciplined buy-side risk management and multi-asset defense.',
    },
    risk: {
      title: 'Daily Market Risk Indicator',
      subtitle: '0–100 Composite Stress Gauge',
      updatedLabel: 'Updated',
      zones: {
        GREEN: 'Low Risk · Risk-On',
        YELLOW: 'Neutral · Choppy Range',
        RED: 'High Risk · Defensive',
      },
      legend: {
        green: '0–35 Risk-On',
        yellow: '36–65 Neutral',
        red: '66–100 Defensive',
      },
      defenseTipLabel: 'Buy-Side Defense Tip',
      defenseTips: {
        GREEN: 'Volatility is contained and cross-asset trends remain constructive; maintain core allocation with disciplined sizing.',
        YELLOW: 'Cross-asset signals are diverging in a range-bound tape; moderate leverage and tighten FX and interest-rate hedging discipline.',
        RED: 'Volatility and safe-haven stress are elevated; prioritize liquidity, trim risk exposure, and reinforce defensive buffers.',
      },
      pillarsHeading: '5-Pillar Risk Breakdown',
      methodologyLink: 'Methodology',
      weightLabel: 'Weight',
      pillarNames: {
        volatility: 'Volatility Stress (VIX)',
        bond_stress: 'Bond Market Stress',
        credit_risk: 'Credit Risk (HYG/LQD)',
        safe_haven: 'Safe-Haven Flows (DXY & Gold)',
        equity_trend: 'Equity Trend (S&P 500)',
      },
    },
    brief: {
      sectionTitle: 'Pre-Market Daily Watchlist',
      sectionSubtitle: 'HK & US Sessions',
      sectionDescription: 'Daily HK (08:30 HKT) & US (20:30 HKT) briefings with historical archive',
      viewAll: 'View All Watchlists',
      hkTitle: 'HK Pre-Market Watchlist',
      usTitle: 'US Pre-Market Watchlist',
      sessionHk: 'HK Pre-Market Watchlist (HKT 08:30)',
      sessionUs: 'US Pre-Market Watchlist (HKT 20:30)',
      riskScorePrefix: 'Risk Indicator',
      readMore: 'Read Full Watchlist',
      recentArchive: 'Recent Archive',
      emptySession: 'No briefing yet—auto-updates at the next session.',
      archiveEyebrow: 'Pre-Market Watchlist Archive',
      archiveTitle: 'Pre-Market Watchlist Archive',
      archiveDescription: 'Complete historical record of HK (08:30 HKT) and US (20:30 HKT) pre-market watchlists with daily Risk Indicator readings.',
      countUnit: 'briefs',
      originalLangBadge: 'Published in Traditional Chinese',
    },
    crossAsset: {
      title: 'Cross-Asset Market Summary',
      subtitle: '10 Core Global Macro Benchmarks',
      description: 'Equities, Rates, FX, Gold, Crypto, and Implied Volatility in one institutional snapshot',
      snapshotLabel: 'Snapshot',
      colAsset: 'Asset / Benchmark',
      colClose: 'Latest Close',
      col1d: '1D Change',
      col5d: '1W Change',
      colDate: 'As Of',
      holidayCarry: 'Holiday Carry',
      assetNames: {
        sp500: 'S&P 500',
        nasdaq: 'Nasdaq Composite',
        hsi: 'Hang Seng Index',
        hstech: 'Hang Seng Tech',
        us10y: 'US 10Y Treasury Yield',
        dxy: 'US Dollar Index (DXY)',
        usdcnh: 'USD / CNH',
        gold: 'Gold Futures',
        btc: 'Bitcoin',
        vix: 'CBOE VIX Index',
      },
    },
    articles: {
      homeTitle: 'Deep-Dive Macro & Buy-Side Notes',
      homeSubtitle: '2–3x Weekly Research',
      homeDescription: 'Institutional flow analysis, real-economy cost transmission, and multi-asset defense frameworks',
      viewAll: 'All Notes',
      archiveEyebrow: 'Deep-Dive Research & Buy-Side Notes',
      archiveTitle: 'Deep-Dive Macro & Buy-Side Notes',
      archiveDescription:
        'Zero market noise, zero stock tips. Focused research on rate cycles, cross-asset flows, supply-chain cash flow, and buy-side risk discipline.',
      readingTime: 'min read',
      riskAtPublish: 'Risk Score at Publish',
      readArticle: 'Read Note',
      originalLangBadge: 'Published in Traditional Chinese',
    },
    footer: {
      subtitle: 'Independent personal investment knowledge & macro commentary — focused on multi-asset allocation, real-business cash flow, and risk education.',
      linkHome: 'Home',
      linkArticles: 'Deep Dives',
      linkAbout: 'About & Methodology',
      copyright: 'JC Invest Talks. All rights reserved.',
      dataSource: 'Market Data: Public feeds (Yahoo Finance / FRED), for educational and research purposes only.',
    },
    disclaimer:
      'Disclaimer: This content is strictly personal market observation and general financial knowledge sharing. It does not constitute investment, legal, or tax advice, nor an offer or solicitation to buy or sell any securities or financial products. Investing involves risk, and past performance is not indicative of future results. Please consult an independent professional advisor before making any investment decision.',
    features: {
      newsFeed: {
        badge: 'MARKET NEWS',
        loading: 'Syncing live global financial headlines...',
        fallbackItems: [
          { title: 'Global Rates Watch: Track US 10Y Treasury Yield & 10Y-2Y Yield Spread Shifts', link: 'https://www.cnbc.com/finance/' },
          { title: 'Cross-Asset Flows: Monitor DXY, USD/CNH & Gold Safe-Haven Momentum', link: 'https://www.cnbc.com/markets/' },
          { title: 'Buy-Side Risk Note: Review Volatility Buffers & FX Forward Hedging Discipline', link: 'https://www.cnbc.com/economy/' },
        ],
      },
      leadMagnet: {
        eyebrow: 'Free Educational Guide',
        title: 'Get the Free Buy-Side Macro Defense & FX Hedging Playbook (PDF)',
        subtitle:
          'Distilling 20+ years of real-economy treasury cash flow and buy-side multi-asset defense: 5-pillar risk scoring, FX Forward discipline, and high-rate barbell frameworks (pure education, zero product pitches).',
        placeholder: 'Enter your email address',
        buttonText: 'Download Free PDF',
        privacyNote: 'Educational macro notes only. Zero spam, unsubscribe anytime.',
        invalidEmail: 'Please enter a valid email address (e.g. name@example.com).',
        successTitle: 'Your Playbook PDF Is Ready!',
        successBody: 'Your download should begin automatically. If not, use the direct button below:',
        manualDownload: 'Download PDF Manually',
      },
      comments: {
        eyebrow: 'Reader Discussion',
        title: 'Comments & Discussion',
        subtitle: 'Share your thoughts on macro flows, business cash flow, or risk frameworks (general educational discussion only—no individual stock tips).',
        setupNote: 'Ready for Giscus (GitHub Discussions). Set PUBLIC_GISCUS_REPO_ID and PUBLIC_GISCUS_CATEGORY_ID in Vercel environment variables to activate live comments.',
        giscusLang: 'en',
      },
    },
    about: {
      pageTitle: 'About JC Invest Talks & Risk Methodology',
      pageDescription:
        'Meet Jacky Chan (陳紀俊), founder of JC Invest Talks: Boston University Questrom alumnus, 20+ years in real-world manufacturing/import-export FX hedging, and 20+ years as a multi-asset buy-side investor.',
      eyebrow: 'About the Founder',
      founderHeading: 'Jacky Chan (陳紀俊)',
      founderSubheading: 'Founder of JC Invest Talks · Business Owner & 20+ Year Multi-Asset Buy-Side Investor',
      introLead:
        'Educated in the United States from secondary school through Boston University (Questrom School of Business, B.S. in Business Administration / Management). Active in live markets since university—spanning US equity day trading, options hedging, volatility management, and disciplined profit locking.',
      introBody:
        'Over the past 20+ years, Jacky has operated family businesses across factory manufacturing/exporting and wholesale importing—managing real-world corporate treasury, FX forward hedging, raw material volatility, and cash-flow timing—while investing across global asset cycles as a principal buy-side participant.',
      highlights: [
        {
          tag: 'Education & Trading Roots',
          title: 'Boston University Questrom · Options & Volatility Discipline',
          body: 'US secondary school & BU Questrom B.S. in Business Administration. Built early market reflexes through university equity day trading, options hedging, volatility management, and profit locking.',
        },
        {
          tag: '20+ Yrs Real-World Business',
          title: 'Factory Export, Wholesale Import & Corporate FX Treasury',
          body: 'Hands-on operator of family manufacturing/export and wholesale import enterprises, executing FX forward hedging to manage currency exposure, raw-material swings, and receivables timing.',
        },
        {
          tag: '20+ Yrs Multi-Asset Buy-Side',
          title: 'Cross-Cycle Principal Allocation',
          body: 'Direct investor across equities, bonds, REITs, high-dividend yield funds, physical real estate (residential, industrial/commercial, retail shops), crypto, NFTs, and commodities.',
        },
      ],
      diffTitle: 'Direct Market Participant vs. Traditional Sell-Side RM Lens',
      diffBody:
        'Unlike traditional private banking relationship managers driven by product-pushing quotas, JC Invest Talks operates 100% from the perspective of a direct market participant, principal investor, and business owner. Every note focuses purely on capital flows, risk-reward asymmetry, and downside defense—never product sales or stock tips.',
      uhnwTitle: 'Deep Empathy for Business Owners & UHNW Families',
      uhnwItems: [
        'Downside protection and capital preservation across macro stress regimes',
        'Cash-flow certainty and multi-currency treasury liquidity',
        'Asset shielding, tax efficiency, and multi-generational succession thinking',
        'Strategic resource connectivity across real-economy industries and capital markets',
      ],
      missionTitle: 'Mission: Genuine Value Creation Across Cycles',
      missionPillars: [
        { label: 'Resource Matchmaking (資源對接)', desc: 'Bridging real-economy supply chains, capital markets, and strategic partners.' },
        { label: 'Holistic Allocation (做配置)', desc: 'Structuring resilient multi-asset frameworks anchored by rates and cross-asset correlations.' },
        { label: 'Wealth Planning (規劃資產)', desc: 'Balancing liquidity, cash-flow yield, and structural downside protection.' },
        { label: 'Long-Term Positioning (長遠佈局)', desc: 'Looking beyond short-term noise toward durable, multi-generational compounding.' },
      ],
      trilingualTitle: 'Trilingual Cross-Market Fluency',
      trilingualBody:
        'Fluent in Cantonese (authentic Hong Kong business & finance vernacular), English (international institutional buy-side framing), and Mandarin (mainland entrepreneur & HNW perspective).',
      methodEyebrow: 'Methodology',
      methodTitle: 'Daily Market Risk Indicator (0–100)',
      methodIntro:
        'Computed automatically from public market data (Yahoo Finance & Federal Reserve FRED), condensing five cross-asset stress dimensions into a single 0–100 composite reading:',
      zones: [
        {
          range: '0 – 35 · Low Risk (Risk-On)',
          desc: 'Contained volatility, stable credit spreads, and healthy equity trend—constructive environment for risk assets.',
          tone: 'green',
        },
        {
          range: '36 – 65 · Neutral (Choppy)',
          desc: 'Diverging cross-asset signals (e.g., equities firm while yields, DXY, or gold rise); moderate leverage and tighten hedging.',
          tone: 'yellow',
        },
        {
          range: '66 – 100 · High Risk (Defensive)',
          desc: 'Spiking volatility, widening credit spreads, or surging safe-haven flows; prioritize liquidity and capital preservation.',
          tone: 'red',
        },
      ],
      tableHeaders: ['Risk Pillar', 'Weight', 'Public Benchmark', 'Buy-Side Logic'],
      pillarsTable: [
        {
          name: '1. Volatility Stress',
          weight: '25%',
          indicator: '^VIX (Level & 5D %)',
          logic: 'Measures implied equity volatility and short-term hedging demand acceleration.',
        },
        {
          name: '2. Bond Market Stress',
          weight: '20%',
          indicator: 'US 10Y (^TNX/DGS10) & 10Y-2Y',
          logic: 'Tracks abrupt risk-free yield spikes and yield-curve (Yield Spread) pressure.',
        },
        {
          name: '3. Credit Risk',
          weight: '20%',
          indicator: 'HYG / LQD Ratio',
          logic: 'High-yield underperformance vs. investment-grade often leads corporate funding stress.',
        },
        {
          name: '4. Safe-Haven Flows',
          weight: '15%',
          indicator: 'DXY (DX-Y.NYB) & Gold (GC=F)',
          logic: 'Simultaneous USD and Gold strength signals elevated institutional defense.',
        },
        {
          name: '5. Equity Breadth & Trend',
          weight: '20%',
          indicator: 'S&P 500 vs 50D / 200D MA',
          logic: 'Gauges benchmark deviation relative to medium- and long-term trend averages.',
        },
      ],
    },
  },
};
