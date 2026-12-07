import { MANDATORY_DISCLAIMER } from './disclaimer';

export type Lang = 'zh-hk' | 'zh-cn' | 'en';

export const LANG_META: Record<Lang, { label: string; htmlLang: string; ogLocale: string; prefix: string }> = {
  'zh-hk': { label: '繁中', htmlLang: 'zh-Hant-HK', ogLocale: 'zh_HK', prefix: '' },
  'zh-cn': { label: '简中', htmlLang: 'zh-Hans-CN', ogLocale: 'zh_CN', prefix: '/zh-cn' },
  en: { label: 'EN', htmlLang: 'en', ogLocale: 'en_US', prefix: '/en' },
};

export function localizedPath(lang: Lang, basePath: '/' | '/articles' | '/briefs' | '/about' | '/privacy'): string {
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
    clean.startsWith('/privacy')
      ? '/privacy'
      : clean.startsWith('/about')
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
    pillars: Array<{ title: string; motto: string; description: string }>;
  };
  risk: {
    title: string;
    subtitle: string;
    updatedLabel: string;
    zones: Record<'GREEN' | 'YELLOW' | 'RED', string>;
    zoneSubNote: string;
    legend: { green: string; yellow: string; red: string };
    defenseTipLabel: string;
    defenseTips: Record<'GREEN' | 'YELLOW' | 'RED', string>;
    footerNote: string;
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
    focusStocksTitle: string;
    globalNewsTitle: string;
    sessionHk: string;
    sessionUs: string;
    sessionFocusStocks: string;
    sessionGlobalNews: string;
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
    delayedFootnote: string;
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
    linkPrivacy: string;
    contactLine: string;
    copyright: string;
    dataSource: string;
  };
  personalBoundary: string;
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
      newsletterHook: string;
      nameLabel: string;
      namePlaceholder: string;
      emailLabel: string;
      placeholder: string;
      interestLabel: string;
      interestPlaceholder: string;
      interestOptions: [string, string, string];
      buttonText: string;
      privacyNote: string;
      consentRequiredPrefix: string;
      consentLinkLabel: string;
      consentRequiredSuffix: string;
      consentMarketing: string;
      consentRequiredError: string;
      invalidEmail: string;
      successTitle: string;
      successBody: string;
      manualDownload: string;
      openPrintableGuide: string;
    };
    comments: {
      eyebrow: string;
      title: string;
      subtitle: string;
      setupNote: string;
      giscusLang: 'zh-TW' | 'zh-CN' | 'en';
    };
    liveRefresh: {
      button: string;
      loading: string;
      realTime: string;
      delayedTemplate: string;
      rowDelayedTemplate: string;
      source: string;
      error: string;
    };
  };
  about: {
    pageTitle: string;
    pageDescription: string;
    eyebrow: string;
    founderHeading: string;
    founderSubheading: string;
    credentials: Array<{ label: string; value: string }>;
    methodEyebrow: string;
    methodTitle: string;
    methodIntro: string;
    zones: Array<{ range: string; desc: string; tone: 'green' | 'yellow' | 'red' }>;
    tableHeaders: [string, string, string, string];
    pillarsTable: Array<{ name: string; weight: string; indicator: string; logic: string }>;
  };
  privacy: {
    pageTitle: string;
    pageDescription: string;
    eyebrow: string;
    heading: string;
    subtitle: string;
    clauses: Array<{ title: string; body: string }>;
  };
}

export const COPY: Record<Lang, SiteCopy> = {
  'zh-hk': {
    brandName: 'JC Invest Talks',
    brandTagline: '宏觀趨勢 ｜ 資本結構 ｜ 週期佈局 ｜ 買方風控',
    defaultDescription:
      'JC Invest Talks — 宏觀趨勢、資本結構、週期佈局與買方風控的個人財經知識平台與每日市場風險溫度計。',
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
      pillars: [
        {
          title: '宏觀趨勢',
          motto: '看清大局，順勢而為',
          description:
            '從每日市場噪音，環球利率走向、流動性變化及地緣經濟格局出發，掌握資金流向的長期大勢，為資產配置定下戰略方向。',
        },
        {
          title: '資本結構',
          motto: '優化架構，構築護城河',
          description:
            '投資回報不僅取決於「買什麼」，更取決於「用什麼架構持有」。從一級半市場（Pre-IPO、基石投資）、企業融資方案，到跨境家族信託與資產隔離設計，以頂層架構提升資本效率與安全性。',
        },
        {
          title: '週期佈局',
          motto: '敬畏週期，精準切換',
          description:
            '經濟有春夏秋冬，資產有輪動節奏。結合經典經濟與債務週期理論，辨識市場處於擴張、過熱、收縮或復甦階段，在不同週期靈活調整股權、債權、另類資產與現金流的配置比例。',
        },
        {
          title: '買方風控',
          motto: '評估風險，守住底線',
          description:
            '有別於傳統賣方只談潛在回報，我們以超過 20 年實戰視角，在每一項決策前先評估下行風險、流動性折讓與對手方信用，確保財富在穿越牛熊週期時依然穩健。',
        },
      ],
    },
    risk: {
      title: '每日市場風險溫度計',
      subtitle: 'Daily Market Risk Indicator',
      updatedLabel: '更新時間',
      zones: {
        GREEN: '波動偏低（低壓力區間）',
        YELLOW: '中性震盪（訊號分化區間）',
        RED: '波動偏高（高壓力警戒區）',
      },
      zoneSubNote: '（僅反映歷史波動與跨資產指標狀態，不構成入市或配置訊號）',
      legend: {
        green: '0–35 低壓力',
        yellow: '36–65 震盪',
        red: '66–100 高壓力',
      },
      defenseTipLabel: '買方研究視角・Buy-Side Research Perspective',
      defenseTips: {
        GREEN: '買方研究視角：跨資產波動率與信用利差維持低位，市場風險溢價收窄；買方框架在此環境下多會留意估值安全邊際及潛在均值回歸風險。',
        YELLOW: '買方研究視角：跨資產訊號分化與區間震盪期間，機構買方一般較著重檢視倉位槓桿水平及匯率、利率對沖紀律。',
        RED: '買方研究視角：VIX 與信用利差同步走闊，市場進入高壓力區間；在買方資產管理實務中，此階段普遍較關注流動性緩衝與下行保護。',
      },
      footerNote: '註：讀數僅反映五大公開跨資產指標之歷史波動與利差狀態，不構成任何入市、倉位配置或買賣訊號。',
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
      sectionDescription: '每日港股 08:30、美股 20:30、每日市場晨報 (08:15) 及全球動態晨報 (08:25) 速覽與過往存檔',
      viewAll: '查看全部歷史清單',
      hkTitle: '港股盤前必看',
      usTitle: '美股盤前必看',
      focusStocksTitle: '每日市場晨報',
      globalNewsTitle: '全球動態晨報',
      sessionHk: '港股盤前必看 (HKT 08:30)',
      sessionUs: '美股盤前必看 (HKT 20:30)',
      sessionFocusStocks: '每日市場晨報：20 大焦點股 (HKT 08:15)',
      sessionGlobalNews: '全球動態晨報：20 條核心新聞 (HKT 08:25)',
      riskScorePrefix: '風險溫度計',
      readMore: '閱讀完整盤前清單',
      recentArchive: '過往紀錄',
      emptySession: '暫無最新清單，待下一個交易時段自動更新。',
      archiveEyebrow: 'Pre-Market Watchlist Archive',
      archiveTitle: '盤前必看清單歷史存檔',
      archiveDescription: '完整保留歷次港股 (08:30)、美股 (20:30)、每日市場晨報 (08:15) 與全球動態晨報 (08:25) 及當日風險溫度計讀數。',
      countUnit: '篇',
      originalLangBadge: '',
    },
    crossAsset: {
      title: '跨資產市場數據一覽',
      subtitle: 'Cross-Asset Market Summary',
      description: '涵蓋美股、港股、A股、利率、匯率、黃金、原油、加密資產及波動率共 14 項核心指標',
      snapshotLabel: '快照時間',
      colAsset: '資產類別 / 指標',
      colClose: '最新收市 / 報價',
      col1d: '單日變動 (1D)',
      col5d: '一週變動 (5D)',
      colDate: '數據日期',
      holidayCarry: '休市沿用',
      delayedFootnote: '註：以上價格及指標為公開市場延遲快照，僅供一般參考，不應作為即時交易或估值依據。',
      assetNames: {
        sp500: '標普500指數',
        dow: '道瓊斯工業指數',
        nasdaq: '納斯達克綜合指數',
        hsi: '恒生指數',
        hstech: '恒生科技指數',
        shanghai: '上證綜合指數',
        shenzhen: '深證成分指數',
        us10y: '美國10年期國債息率',
        dxy: '美元指數 (DXY)',
        usdcnh: '美元兌離岸人民幣',
        gold: '現貨/期貨黃金',
        wti_oil: 'WTI 原油期貨',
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
      linkPrivacy: '《個人資料收集聲明》',
      contactLine: '獨立財經知識與宏觀研究筆記｜聯絡電郵：',
      copyright: 'JC Invest Talks',
      dataSource: '數據來源：公開市場數據 (Yahoo Finance / FRED)，僅供教育及研究參考。',
    },
    personalBoundary:
      'JC Invest Talks 本網站由陳紀俊（Jacky Chan，證監會中央編號: BXR415）以個人名義營運的財經知識與宏觀研究分享平台，專注探討宏觀流動性、資本結構、利率週期與買方風險管理。本平台所有內容純屬個人市場觀察及一般財經教育用途，與其所屬之任何持牌法團或僱主並無關聯，亦不代表任何機構立場。本平台絕不提供任何個股買賣建議、目標價或金融產品推銷。',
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
        eyebrow: '免費機構級實戰工具 ｜ FREE EXECUTIVE GUIDE',
        title: '下載《投資理念: 4核、8大 - 買方檢視清單》PDF',
        subtitle:
          '超過 20 年買方實戰經驗，將「宏觀趨勢、資本結構、週期佈局、買方風控」轉化為可直接執行的買方自我體檢指標（附繁中、簡中及英三語版）。',
        newsletterHook:
          '市場雜音太多？留下電郵，定期獲取結構化的宏觀週期分析與財經教育筆記。',
        nameLabel: '稱呼（選填）',
        namePlaceholder: '陳先生 / Mr. Chan',
        emailLabel: '電子郵箱（必填）',
        placeholder: 'name@example.com',
        interestLabel: '關注領域（選填）',
        interestPlaceholder: '請選擇您最關注的主題',
        interestOptions: [
          '宏觀趨勢與多元資產配置',
          '一級半市場與企業融資方案',
          '跨境財富架構與家族傳承',
        ],
        buttonText: '立即免費獲取 PDF 檢視表',
        privacyNote: '我們尊重您的私隱，絕不發送垃圾訊息。本資料僅供市場教育及架構參考用途。',
        consentRequiredPrefix: '（必選）本人已閱讀並明白',
        consentLinkLabel: '《個人資料收集聲明》',
        consentRequiredSuffix: '，同意提供上述電郵地址以接收《JC 財策室：4大核心投資理念 × 8大買方檢視清單》PDF 下載連結。',
        consentMarketing: '（可選）本人同意接收 JC Invest Talks 日後發出的市場研究筆記及財經教育資訊電郵，並明白可隨時透過電郵內的連結取消訂閱。',
        consentRequiredError: '請先勾選同意《個人資料收集聲明》以領取 PDF。',
        invalidEmail: '請輸入有效的電子郵箱地址（例如 name@example.com）。',
        successTitle: '已為您準備好《4大核心 × 8大買方檢視清單》！',
        successBody: '系統已自動開始下載 PDF；您亦可直接開啟「三語對照 A4 列印版」線上檢視或另存完整 PDF：',
        manualDownload: '手動下載 PDF 檢視表',
        openPrintableGuide: '開啟三語對照 A4 列印版',
      },
      comments: {
        eyebrow: 'Reader Discussion・讀者交流區',
        title: '留言與交流討論',
        subtitle: '歡迎分享您對宏觀趨勢、實業現金流或風險管理框架的看法（交流內容僅作一般知識討論，請勿發表個股買賣建議）。',
        setupNote: '討論區已預留 Giscus (GitHub Discussions) 掛載介面，設定 PUBLIC_GISCUS_REPO_ID 及 PUBLIC_GISCUS_CATEGORY_ID 後即可即時啟用。',
        giscusLang: 'zh-TW',
      },
      liveRefresh: {
        button: '刷新數據',
        loading: '更新中...',
        realTime: '即時報價',
        delayedTemplate: '延遲 {m} 分鐘',
        rowDelayedTemplate: '{m}m延遲',
        source: 'Yahoo Finance',
        error: '暫時未能連線，請稍後再試',
      },
    },
    about: {
      pageTitle: '關於我與風險指標方法論',
      pageDescription:
        'JC Invest Talks 創辦人陳紀俊 (Jacky Chan)：上市集團家辦聯席董事、證監會持牌專業人士、超過 20 年金融投資經驗，畢業於美國波士頓大學金融學。',
      eyebrow: 'About Me・關於我',
      founderHeading: '陳紀俊 (Jacky Chan)',
      founderSubheading: 'JC Invest Talks 創辦人',
      credentials: [
        { label: '現任職務', value: '擔任上市集團家辦-聯席董事' },
        { label: '專業資格', value: '持有證監會專業牌照（中央編號: BXR415）' },
        { label: '市場資歷', value: '金融投資超過 20 年經驗' },
        { label: '學術背景', value: '畢業於美國波士頓大學（主修金融學）' },
      ],
      methodEyebrow: 'Methodology・指標方法論',
      methodTitle: '每日市場風險溫度計 (Daily Market Risk Indicator)',
      methodIntro:
        '本指標透過公開市場數據（Yahoo Finance 與美國聯儲局 FRED 資料庫）自動化計算，將跨資產壓力濃縮為 0 至 100 分的綜合風險讀數，協助讀者快速把握市場防禦或進攻的整體環境：',
      zones: [
        {
          range: '0 – 35 分｜波動偏低（低壓力區間）',
          desc: '跨資產波動率與信用利差維持低位、風險溢價收窄；僅反映歷史波動狀態，不構成入市或配置訊號。',
          tone: 'green',
        },
        {
          range: '36 – 65 分｜中性震盪（訊號分化區間）',
          desc: '跨資產訊號出現分化（例如股強債弱或美元與黃金同升），市場處於區間震盪觀察階段。',
          tone: 'yellow',
        },
        {
          range: '66 – 100 分｜波動偏高（高壓力警戒區）',
          desc: '波動率抽升、信用利差走闊或避險壓力上升；僅反映跨資產壓力狀態，不構成任何買賣或配置指令。',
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
    privacy: {
      pageTitle: '個人資料收集聲明 (PDPO)',
      pageDescription: 'JC Invest Talks 依據香港《個人資料（私隱）條例》（第486章）訂立之個人資料收集聲明。',
      eyebrow: 'Personal Information Collection Statement・香港《個人資料（私隱）條例》（第486章）',
      heading: '《個人資料收集聲明》',
      subtitle: 'JC Invest Talks 尊重您的個人私隱，並嚴格遵守香港特別行政區《個人資料（私隱）條例》（第486章）（PDPO）。',
      clauses: [
        {
          title: '1. 資料收集目的',
          body: '當您於本網站自願提交稱呼、電子郵箱地址及關注領域時，有關資料僅用於：(a) 向您發送或提供《JC 財策室：4大核心投資理念 × 8大買方檢視清單》PDF 教育資料；以及 (b) 在您明確勾選額外同意選項的情況下，向您發送 JC Invest Talks 日後發佈的市場研究筆記及一般財經教育資訊。',
        },
        {
          title: '2. 個人資料之使用與保密（絕不轉售或移交第三方機構）',
          body: '本網站由陳紀俊（Jacky Chan，證監會中央編號: BXR415）以個人名義獨立營運。您所提交的個人資料僅供本網站營運及資料傳送之用，絕不會出售、出租、交換或轉移予任何第三方金融機構、持牌法團、僱主或促銷商作任何商業或產品推銷用途。',
        },
        {
          title: '3. 資料保留與安全措施',
          body: '本網站僅於達成上述收集目的所需的合理期間內保留您的個人資料，並採取合理可行的技術及管理措施防止未經授權的查閱、處理或刪除。若您要求取消訂閱或刪除資料，我們將於合理時間內從名單中永久移除您的紀錄。',
        },
        {
          title: '4. 查閱、更正及刪除個人資料之權利',
          body: '根據香港《個人資料（私隱）條例》（第486章），您有權隨時要求查閱、更正或永久刪除本網站所持有關於您的個人資料，或撤回接收資訊之同意。如有任何查詢或刪除申請，請電郵至 jcinvesttalks@gmail.com。',
        },
      ],
    },
  },

  'zh-cn': {
    brandName: 'JC Invest Talks',
    brandTagline: '宏观趋势 ｜ 资本结构 ｜ 周期布局 ｜ 买方风控',
    defaultDescription:
      'JC Invest Talks — 宏观趋势、资本结构、周期布局与买方风控的个人财经知识平台与每日市场风险温度计。',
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
      pillars: [
        {
          title: '宏观趋势',
          motto: '看清大局，顺势而为',
          description:
            '从每日市场噪音、环球利率走向、流动性变化及地缘经济格局出发，掌握资金流向的长期大势，为资产配置定下战略方向。',
        },
        {
          title: '资本结构',
          motto: '优化架构，构筑护城河',
          description:
            '投资回报不仅取决于“买什么”，更取决于“用什么架构持有”。从一级半市场（Pre-IPO、基石投资）、企业融资方案，到跨境家族信托与资产隔离设计，以顶层架构提升资本效率与安全性。',
        },
        {
          title: '周期布局',
          motto: '敬畏周期，精准切换',
          description:
            '经济有春夏秋冬，资产有轮动节奏。结合经典经济与债务周期理论，辨识市场处于扩张、过热、收缩或复苏阶段，在不同周期灵活调整股权、债权、另类资产与现金流的配置比例。',
        },
        {
          title: '买方风控',
          motto: '评估风险，守住底线',
          description:
            '有别于传统卖方只谈潜在回报，我们以超过 20 年实战视角，在每一项决策前先评估下行风险、流动性折让与对手方信用，确保财富在穿越牛熊周期时依然稳健。',
        },
      ],
    },
    risk: {
      title: '每日市场风险温度计',
      subtitle: 'Daily Market Risk Indicator',
      updatedLabel: '更新时间',
      zones: {
        GREEN: '波动偏低（低压力区间）',
        YELLOW: '中性震荡（信号分化区间）',
        RED: '波动偏高（高压力警戒区）',
      },
      zoneSubNote: '（仅反映历史波动与跨资产指标状态，不构成入市或配置信号）',
      legend: {
        green: '0–35 低压力',
        yellow: '36–65 震荡',
        red: '66–100 高压力',
      },
      defenseTipLabel: '买方研究视角・Buy-Side Research Perspective',
      defenseTips: {
        GREEN: '买方研究视角：跨资产波动率与信用利差维持低位，市场风险溢价收窄；买方框架在此环境下多会留意估值安全边际及潜在均值回归风险。',
        YELLOW: '买方研究视角：跨资产信号分化与区间震荡期间，机构买方一般较着重检视仓位杠杆水平及汇率、利率对冲纪律。',
        RED: '买方研究视角：VIX 与信用利差同步走阔，市场进入高压力区间；在买方资产管理实务中，此阶段普遍较关注流动性缓冲与下行保护。',
      },
      footerNote: '注：读数仅反映五大公开跨资产指标之历史波动与利差状态，不构成任何入市、仓位配置或买卖信号。',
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
      sectionDescription: '每日港股 08:30、美股 20:30、每日市场晨报 (08:15) 及全球动态晨报 (08:25) 速览与过往存档',
      viewAll: '查看全部历史清单',
      hkTitle: '港股盘前必看',
      usTitle: '美股盘前必看',
      focusStocksTitle: '每日市场晨报',
      globalNewsTitle: '全球动态晨报',
      sessionHk: '港股盘前必看 (HKT 08:30)',
      sessionUs: '美股盘前必看 (HKT 20:30)',
      sessionFocusStocks: '每日市场晨报：20 大焦点股 (HKT 08:15)',
      sessionGlobalNews: '全球动态晨报：20 条核心新闻 (HKT 08:25)',
      riskScorePrefix: '风险温度计',
      readMore: '阅读完整盘前清单',
      recentArchive: '过往记录',
      emptySession: '暂无最新清单，待下一个交易时段自动更新。',
      archiveEyebrow: 'Pre-Market Watchlist Archive',
      archiveTitle: '盘前必看清单历史存档',
      archiveDescription: '完整保留历次港股 (08:30)、美股 (20:30)、每日市场晨报 (08:15) 与全球动态晨报 (08:25) 及当日风险温度计读数。',
      countUnit: '篇',
      originalLangBadge: '繁体中文原文',
    },
    crossAsset: {
      title: '跨资产市场数据一览',
      subtitle: 'Cross-Asset Market Summary',
      description: '涵盖美股、港股、A股、利率、汇率、黄金、原油、加密资产及波动率共 14 项核心指标',
      snapshotLabel: '快照时间',
      colAsset: '资产类别 / 指标',
      colClose: '最新收盘 / 报价',
      col1d: '单日变动 (1D)',
      col5d: '一周变动 (5D)',
      colDate: '数据日期',
      holidayCarry: '休市沿用',
      delayedFootnote: '注：以上价格及指标为公开市场延迟快照，仅供参考，不应作为实时交易或估值依据。',
      assetNames: {
        sp500: '标普500指数',
        dow: '道琼斯工业指数',
        nasdaq: '纳斯达克综合指数',
        hsi: '恒生指数',
        hstech: '恒生科技指数',
        shanghai: '上证综合指数',
        shenzhen: '深证成指',
        us10y: '美国10年期国债收益率',
        dxy: '美元指数 (DXY)',
        usdcnh: '美元兑离岸人民币',
        gold: '现货/期货黄金',
        wti_oil: 'WTI 原油期货',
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
      linkPrivacy: '《个人资料收集声明》',
      contactLine: '独立财经知识与宏观研究笔记｜联系邮箱：',
      copyright: 'JC Invest Talks',
      dataSource: '数据来源：公开市场数据 (Yahoo Finance / FRED)，仅供教育及研究参考。',
    },
    personalBoundary:
      'JC Invest Talks 本网站由陈纪俊（Jacky Chan，证监会中央编号: BXR415）以个人名义运营的财经知识与宏观研究分享平台，专注探讨宏观流动性、资本结构、利率周期与买方风险管理。本平台所有内容纯属个人市场观察及一般财经教育用途，与其所属之任何持牌法团或雇主并无关联，亦不代表任何机构立场。本平台绝不提供任何个股买卖建议、目标价或金融产品推销。',
    disclaimer:
      '免责声明：本网站上之资讯仅供一般参考及市场教育用途。其并不构成任何法律、税务或投资意见，亦不构成对任何人士发出进行当中所述之任何证券购入、购买或认购之邀请、要约、建议或招揽。过往表现并非未来业绩之指标，作出任何投资或财务决定前，请咨询独立持牌专业顾问。',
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
        eyebrow: '免费机构级实战工具 ｜ FREE EXECUTIVE GUIDE',
        title: '下载《投资理念: 4核、8大 - 买方检视清单》PDF',
        subtitle:
          '超过 20 年买方实战经验，将“宏观趋势、资本结构、周期布局、买方风控”转化为可直接执行的买方自我体检指标（附繁中、简中及英三语版）。',
        newsletterHook:
          '市场杂音太多？留下电邮，定期获取结构化的宏观周期分析与财经教育笔记。',
        nameLabel: '称呼（选填）',
        namePlaceholder: '陈先生 / Mr. Chan',
        emailLabel: '电子邮箱（必填）',
        placeholder: 'name@example.com',
        interestLabel: '关注领域（选填）',
        interestPlaceholder: '请选择您最关注的主题',
        interestOptions: [
          '宏观趋势与多元资产配置',
          '一级半市场与企业融资方案',
          '跨境财富架构与家族传承',
        ],
        buttonText: '立即免费获取 PDF 检视表',
        privacyNote: '我们尊重您的隐私，绝不发送垃圾信息。本资料仅供市场教育及架构参考用途。',
        consentRequiredPrefix: '（必选）本人已阅读并明白',
        consentLinkLabel: '《个人资料收集声明》',
        consentRequiredSuffix: '，同意提供上述电子邮箱地址以接收《JC 财策室：4大核心投资理念 × 8大买方检视清单》PDF 下载链接。',
        consentMarketing: '（可选）本人同意接收 JC Invest Talks 日后发出的市场研究笔记及财经教育资讯电邮，并明白可随时通过电邮内的链接取消订阅。',
        consentRequiredError: '请先勾选同意《个人资料收集声明》以领取 PDF。',
        invalidEmail: '请输入有效的电子邮箱地址（例如 name@example.com）。',
        successTitle: '已为您准备好《4大核心 × 8大买方检视清单》！',
        successBody: '系统已自动开始下载 PDF；您也可直接打开“三语对照 A4 打印版”在线浏览或另存完整 PDF：',
        manualDownload: '手动下载 PDF 检视表',
        openPrintableGuide: '打开三语对照 A4 打印版',
      },
      comments: {
        eyebrow: 'Reader Discussion・读者交流区',
        title: '留言与交流讨论',
        subtitle: '欢迎分享您对宏观趋势、实业现金流或风险管理框架的看法（交流内容仅作一般知识讨论，请勿发表个股买卖建议）。',
        setupNote: '讨论区已预留 Giscus (GitHub Discussions) 挂载接口，配置 PUBLIC_GISCUS_REPO_ID 及 PUBLIC_GISCUS_CATEGORY_ID 后即可实时启用。',
        giscusLang: 'zh-CN',
      },
      liveRefresh: {
        button: '刷新数据',
        loading: '更新中...',
        realTime: '实时报价',
        delayedTemplate: '延迟 {m} 分钟',
        rowDelayedTemplate: '{m}m延迟',
        source: 'Yahoo Finance',
        error: '暂时未能连接，请稍后再试',
      },
    },
    about: {
      pageTitle: '关于我与风险指标方法论',
      pageDescription:
        'JC Invest Talks 创始人陈纪俊 (Jacky Chan)：上市集团家办联席董事、证监会持牌专业人士、超过 20 年金融投资经验，毕业于美国波士顿大学金融学。',
      eyebrow: 'About Me・关于我',
      founderHeading: '陈纪俊 (Jacky Chan)',
      founderSubheading: 'JC Invest Talks 创始人',
      credentials: [
        { label: '现任职务', value: '担任上市集团家办-联席董事' },
        { label: '专业资格', value: '持有证监会专业牌照（中央编号: BXR415）' },
        { label: '市场资历', value: '金融投资超过 20 年经验' },
        { label: '学术背景', value: '毕业于美国波士顿大学（主修金融学）' },
      ],
      methodEyebrow: 'Methodology・指标方法论',
      methodTitle: '每日市场风险温度计 (Daily Market Risk Indicator)',
      methodIntro:
        '本指标通过公开市场数据（Yahoo Finance 与美联储 FRED 数据库）自动化计算，将跨资产压力浓缩为 0 至 100 分的综合风险读数，协助读者快速把握市场防御或进攻的整体环境：',
      zones: [
        {
          range: '0 – 35 分｜波动偏低（低压力区间）',
          desc: '跨资产波动率与信用利差维持低位、风险溢价收窄；仅反映历史波动状态，不构成入市或配置信号。',
          tone: 'green',
        },
        {
          range: '36 – 65 分｜中性震荡（信号分化区间）',
          desc: '跨资产信号出现分化（例如股强债弱或美元与黄金同升），市场处于区间震荡观察阶段。',
          tone: 'yellow',
        },
        {
          range: '66 – 100 分｜波动偏高（高压力警戒区）',
          desc: '波动率抽升、信用利差走阔或避险压力上升；仅反映跨资产压力状态，不构成任何买卖或配置指令。',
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
    privacy: {
      pageTitle: '个人资料收集声明 (PDPO)',
      pageDescription: 'JC Invest Talks 依据香港《个人资料（私隐）条例》（第486章）订立之个人资料收集声明。',
      eyebrow: 'Personal Information Collection Statement・香港《个人资料（私隐）条例》（第486章）',
      heading: '《个人资料收集声明》',
      subtitle: 'JC Invest Talks 尊重您的个人隐私，并严格遵守香港特别行政区《个人资料（私隐）条例》（第486章）（PDPO）。',
      clauses: [
        {
          title: '1. 资料收集目的',
          body: '当您于本网站自愿提交称呼、电子邮箱地址及关注领域时，有关资料仅用于：(a) 向您发送或提供《JC 财策室：4大核心投资理念 × 8大买方检视清单》PDF 教育资料；以及 (b) 在您明确勾选额外同意选项的情况下，向您发送 JC Invest Talks 日后发布的市场研究笔记及一般财经教育资讯。',
        },
        {
          title: '2. 个人资料之使用与保密（绝不转售或移交第三方机构）',
          body: '本网站由陈纪俊（Jacky Chan，证监会中央编号: BXR415）以个人名义独立营运。您所提交的个人资料仅供本网站营运及资料传送之用，绝不会出售、出租、交换或转移予任何第三方金融机构、持牌法团、雇主或促销商作任何商业或产品推销用途。',
        },
        {
          title: '3. 资料保留与安全措施',
          body: '本网站仅于达成上述收集目的所需的合理期间内保留您的个人资料，并采取合理可行的技术及管理措施防止未经授权的查阅、处理或删除。若您要求取消订阅或删除资料，我们将在合理时间内从名单中永久移除您的记录。',
        },
        {
          title: '4. 查阅、更正及删除个人资料之权利',
          body: '根据香港《个人资料（私隐）条例》（第486章），您有权随时要求查阅、更正或永久删除本网站所持有关您的个人资料，或撤回接收资讯之同意。如有任何查询或删除申请，请电邮至 jcinvesttalks@gmail.com。',
        },
      ],
    },
  },

  en: {
    brandName: 'JC Invest Talks',
    brandTagline: 'Macro Trends | Capital Structure | Cycle Positioning | Buy-Side Risk',
    defaultDescription:
      'JC Invest Talks — Independent financial knowledge platform and Daily Market Risk Indicator focused on Macro Trends, Capital Structure, Cycle Positioning, and Buy-Side Risk.',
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
      pillars: [
        {
          title: 'Macro Trends',
          motto: 'See the Big Picture, Move with the Trend',
          description:
            'Cut through daily market noise by tracking global rate paths, liquidity shifts, and geo-economic realignments to establish strategic direction for long-term capital allocation.',
        },
        {
          title: 'Capital Structure',
          motto: 'Optimize Structure, Build the Moat',
          description:
            'Returns depend not only on what you own, but how you hold it—from pre-IPO and cornerstone placements to corporate financing, cross-border family trusts, and asset-shielding architecture.',
        },
        {
          title: 'Cycle Positioning',
          motto: 'Respect the Cycle, Pivot with Precision',
          description:
            'Guided by economic and debt-cycle frameworks, identify expansion, overheating, contraction, and recovery phases to dynamically rebalance equities, credit, alternatives, and cash flow.',
        },
        {
          title: 'Buy-Side Risk',
          motto: 'Assess the Risk, Protect the Downside',
          description:
            'Unlike sell-side pitches focused solely on upside, 20+ years of principal market experience puts downside risk, liquidity discounts, and counterparty credit first across every cycle.',
        },
      ],
    },
    risk: {
      title: 'Daily Market Risk Indicator',
      subtitle: '0–100 Composite Stress Gauge',
      updatedLabel: 'Updated',
      zones: {
        GREEN: 'Low Volatility (Low-Stress Regime)',
        YELLOW: 'Neutral (Divergent Signals)',
        RED: 'Elevated Volatility (High-Stress Zone)',
      },
      zoneSubNote: '(Reflects historical volatility and cross-asset indicators only; not an entry or allocation signal)',
      legend: {
        green: '0–35 Low Stress',
        yellow: '36–65 Neutral',
        red: '66–100 High Stress',
      },
      defenseTipLabel: 'Buy-Side Research Perspective',
      defenseTips: {
        GREEN: 'Buy-Side Research Perspective: Cross-asset volatility and credit spreads remain low with compressed risk premia; institutional frameworks typically examine valuation margins of safety and potential mean-reversion risk in this regime.',
        YELLOW: 'Buy-Side Research Perspective: During periods of cross-asset divergence and range-bound trading, institutional buy-side practice generally emphasizes reviewing leverage levels alongside FX and interest-rate hedging discipline.',
        RED: 'Buy-Side Research Perspective: Both VIX and credit spreads have widened into a high-stress regime; in buy-side asset management practice, this phase typically centers on liquidity buffers and downside protection.',
      },
      footerNote: 'Note: Readings solely reflect historical volatility and spread states across five public cross-asset indicators and do not constitute any entry, allocation, or trading signal.',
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
      sectionSubtitle: 'Daily Briefings',
      sectionDescription: 'Daily HK (08:30), US (20:30), Market Morning Brief (08:15) & Global News Brief (08:25) with archives',
      viewAll: 'View All Watchlists',
      hkTitle: 'HK Pre-Market Watchlist',
      usTitle: 'US Pre-Market Watchlist',
      focusStocksTitle: 'Daily Market Morning Brief',
      globalNewsTitle: 'Global Macro News Brief',
      sessionHk: 'HK Pre-Market Watchlist (HKT 08:30)',
      sessionUs: 'US Pre-Market Watchlist (HKT 20:30)',
      sessionFocusStocks: 'Daily Market Morning Brief: 20 Focus Stocks (HKT 08:15)',
      sessionGlobalNews: 'Global Macro News Brief: 20 Key Headlines (HKT 08:25)',
      riskScorePrefix: 'Risk Indicator',
      readMore: 'Read Full Watchlist',
      recentArchive: 'Recent Archive',
      emptySession: 'No briefing yet—auto-updates at the next session.',
      archiveEyebrow: 'Pre-Market Watchlist Archive',
      archiveTitle: 'Pre-Market Watchlist Archive',
      archiveDescription: 'Complete historical record of HK (08:30), US (20:30), Daily Market Morning Brief (08:15), and Global Macro News Brief (08:25) with Risk Indicator readings.',
      countUnit: 'briefs',
      originalLangBadge: 'Published in Traditional Chinese',
    },
    crossAsset: {
      title: 'Cross-Asset Market Summary',
      subtitle: '14 Core Global Macro Benchmarks',
      description: 'US/HK/China Equities, Rates, FX, Gold, WTI Crude Oil, Crypto, and Implied Volatility in one snapshot',
      snapshotLabel: 'Snapshot',
      colAsset: 'Asset / Benchmark',
      colClose: 'Latest Close',
      col1d: '1D Change',
      col5d: '1W Change',
      colDate: 'As Of',
      holidayCarry: 'Holiday Carry',
      delayedFootnote: 'Note: Prices and indicators above are delayed public market snapshots provided for general reference only and should not be relied upon for real-time trading or valuation.',
      assetNames: {
        sp500: 'S&P 500',
        dow: 'Dow Jones',
        nasdaq: 'Nasdaq Composite',
        hsi: 'Hang Seng Index',
        hstech: 'Hang Seng Tech',
        shanghai: 'Shanghai Composite',
        shenzhen: 'Shenzhen Component',
        us10y: 'US 10Y Treasury Yield',
        dxy: 'US Dollar Index (DXY)',
        usdcnh: 'USD / CNH',
        gold: 'Gold Futures',
        wti_oil: 'WTI Crude Oil',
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
      linkPrivacy: 'Personal Information Collection Statement',
      contactLine: 'Independent Financial Knowledge & Macro Research Notes | Contact: ',
      copyright: 'JC Invest Talks',
      dataSource: 'Market Data: Public feeds (Yahoo Finance / FRED), for educational and research purposes only.',
    },
    personalBoundary:
      'JC Invest Talks is a personal financial knowledge and macro research sharing platform independently operated by Jacky Chan (陳紀俊, SFC Central Entity No.: BXR415) in his personal capacity, focusing on macro liquidity, capital structure, interest-rate cycles, and buy-side risk management. All content on this platform represents personal market observations for general financial education only; it is not affiliated with any licensed corporation or employer and does not represent any institutional view. This platform never provides individual stock buy/sell recommendations, target prices, or financial product promotions.',
    disclaimer:
      'Disclaimer: The information on this website is provided for general reference and market education purposes only. It does not constitute legal, tax, or investment advice, nor does it constitute an invitation, offer, recommendation, or solicitation to any person to acquire, purchase, or subscribe for any securities mentioned herein. Past performance is not indicative of future results. Please consult an independent licensed professional advisor before making any investment or financial decisions.',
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
        eyebrow: 'FREE EXECUTIVE GUIDE ｜ 免費機構級實戰工具',
        title: 'Download "Investment Philosophy: 4 Cores, 8 Disciplines — Buy-Side Checklist" PDF',
        subtitle:
          'Distilled from 20+ years of direct buy-side experience, translating Macro Trends, Capital Structure, Cycle Positioning, and Buy-Side Risk Control into actionable buy-side self-audit checkpoints (includes Traditional Chinese, Simplified Chinese & English editions).',
        newsletterHook:
          'Too much market noise? Leave your email for periodic structured macro-cycle analysis and financial education notes.',
        nameLabel: 'Name / Title (Optional)',
        namePlaceholder: 'Mr. Chan / 陳先生',
        emailLabel: 'Email Address (Required)',
        placeholder: 'name@example.com',
        interestLabel: 'Primary Area of Interest (Optional)',
        interestPlaceholder: 'Select your primary area of interest',
        interestOptions: [
          'Macro & Multi-Asset Allocation',
          '1.5-Market (Pre-IPO) & Corporate Finance',
          'Cross-Border Wealth & Succession',
        ],
        buttonText: 'Get Complimentary PDF Checklist',
        privacyNote: 'We respect your privacy and never spam. Provided strictly for general educational and structural reference.',
        consentRequiredPrefix: '(Required) I have read and understood the ',
        consentLinkLabel: 'Personal Information Collection Statement',
        consentRequiredSuffix: ', and consent to providing my email address above to receive the JC Invest Talks: 4 Core Pillars × 8 Buy-Side Investment Checklist PDF download link.',
        consentMarketing: '(Optional) I consent to receiving future market research notes and financial education emails from JC Invest Talks, and understand I may unsubscribe at any time via the link in any email.',
        consentRequiredError: 'Please check the required Personal Information Collection Statement consent box to download the PDF.',
        invalidEmail: 'Please enter a valid email address (e.g. name@example.com).',
        successTitle: 'Your Executive Checklist PDF Is Ready!',
        successBody: 'Your PDF download has started automatically. You can also open the full trilingual A4 printable edition below:',
        manualDownload: 'Download PDF Manually',
        openPrintableGuide: 'Open Trilingual A4 Printable Edition',
      },
      comments: {
        eyebrow: 'Reader Discussion',
        title: 'Comments & Discussion',
        subtitle: 'Share your thoughts on macro flows, business cash flow, or risk frameworks (general educational discussion only—no individual stock tips).',
        setupNote: 'Ready for Giscus (GitHub Discussions). Set PUBLIC_GISCUS_REPO_ID and PUBLIC_GISCUS_CATEGORY_ID in Vercel environment variables to activate live comments.',
        giscusLang: 'en',
      },
      liveRefresh: {
        button: 'Refresh',
        loading: 'Refreshing...',
        realTime: 'Real-Time',
        delayedTemplate: 'Delayed {m} mins',
        rowDelayedTemplate: '{m}m delay',
        source: 'Yahoo Finance',
        error: 'Unable to refresh right now',
      },
    },
    about: {
      pageTitle: 'About Me & Risk Methodology',
      pageDescription:
        'Jacky Chan (陳紀俊), founder of JC Invest Talks: Associate Director at a Listed Group Family Office, SFC Licensed Professional, 20+ years of financial market experience, B.S. in Finance from Boston University.',
      eyebrow: 'About Me',
      founderHeading: 'Jacky Chan (陳紀俊)',
      founderSubheading: 'Founder, JC Invest Talks',
      credentials: [
        { label: 'Role', value: 'Associate Director, Listed Group Family Office' },
        { label: 'Credential', value: 'SFC Licensed Professional (CE No.: BXR415)' },
        { label: 'Experience', value: '20+ Years of Financial Market & Investment Experience' },
        { label: 'Education', value: 'B.S. in Finance, Boston University (USA)' },
      ],
      methodEyebrow: 'Methodology',
      methodTitle: 'Daily Market Risk Indicator (0–100)',
      methodIntro:
        'Computed automatically from public market data (Yahoo Finance & Federal Reserve FRED), condensing five cross-asset stress dimensions into a single 0–100 composite reading:',
      zones: [
        {
          range: '0 – 35 · Low Volatility (Low-Stress Regime)',
          desc: 'Cross-asset volatility and credit spreads remain low with compressed risk premia; reflects historical volatility only, not an entry signal.',
          tone: 'green',
        },
        {
          range: '36 – 65 · Neutral (Divergent Signals)',
          desc: 'Diverging cross-asset signals (e.g., equities firm while yields, DXY, or gold rise) in a range-bound observation regime.',
          tone: 'yellow',
        },
        {
          range: '66 – 100 · Elevated Volatility (High-Stress Zone)',
          desc: 'Spiking volatility, widening credit spreads, or surging safe-haven stress; reflects market stress only, not a trading or allocation instruction.',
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
    privacy: {
      pageTitle: 'Personal Information Collection Statement (PDPO)',
      pageDescription: 'Personal Information Collection Statement of JC Invest Talks in accordance with the Hong Kong Personal Data (Privacy) Ordinance (Cap. 486).',
      eyebrow: 'Hong Kong Personal Data (Privacy) Ordinance (Cap. 486)',
      heading: 'Personal Information Collection Statement',
      subtitle: 'JC Invest Talks respects your privacy and complies strictly with the Personal Data (Privacy) Ordinance (Cap. 486) of the Hong Kong Special Administrative Region.',
      clauses: [
        {
          title: '1. Purpose of Collection',
          body: 'When you voluntarily submit your name/title, email address, and area of interest on this website, such data is collected solely for: (a) delivering the complimentary JC Invest Talks: 4 Core Pillars × 8 Buy-Side Investment Checklist PDF; and (b) where you explicitly check the separate optional consent box, sending future market research notes and general financial education emails from JC Invest Talks.',
        },
        {
          title: '2. Use & Confidentiality (Zero Sale or Third-Party Transfer)',
          body: 'This website is independently operated by Jacky Chan (SFC CE No.: BXR415) in his personal capacity. Personal data submitted here is used solely for website operations and educational content delivery, and will never be sold, rented, exchanged, or transferred to any third-party financial institution, licensed corporation, employer, or marketer for commercial or product-promotion purposes.',
        },
        {
          title: '3. Data Retention & Security',
          body: 'We retain your personal data only for as long as reasonably necessary to fulfill the purposes stated above and maintain reasonable technical and administrative safeguards against unauthorized access, processing, or erasure. Upon any unsubscribe or deletion request, your record will be permanently removed within a reasonable timeframe.',
        },
        {
          title: '4. Rights of Access, Correction & Deletion',
          body: 'Under the Hong Kong Personal Data (Privacy) Ordinance (Cap. 486), you have the right to request access to, correction of, or permanent deletion of your personal data held by this website, or to withdraw consent to receive emails at any time. Please direct all enquiries or deletion requests to jcinvesttalks@gmail.com.',
        },
      ],
    },
  },
};
