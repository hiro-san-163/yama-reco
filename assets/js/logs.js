/* ■ ファイルの概要（このJSの役割・読み込まれるページ・操作するHTML要素） */
// 山行検索ページ（logs/index.html）で、複数の山行データを読み込み、条件検索・並べ替え・ページ送りを行います。
// 検索フォーム、検索条件の表示欄、件数・結果一覧、ページ送りを操作します。
// ▼ 検索対象データの設定
const PRIMARY_DATA_SOURCE = {
  id: 'hiro',
  label: 'hiro-san',
  fileName: 'records_master.json',
  bgColor: 'rgba(20, 75, 51, 0.14)',
  textColor: 'var(--color-primary-dark)'
};

document.addEventListener('DOMContentLoaded', async () => {

  // ▼ ページの要素と検索状態を準備する処理
  const logsPage = document.querySelector('.logs-page');
  const pageDescription = document.querySelector('.page-description');
  const sourceCheckboxGroup = document.querySelector('.logs-filter-sources .checkbox-group');
  const logsList = document.getElementById('logsList');
  const logsCount = document.getElementById('logsCount');
  const logsFilterPanel = document.getElementById('logsFilterPanel');
  const logsConditionBar = document.getElementById('logsConditionBar');
  const logsConditionSummary = document.getElementById('logsConditionSummary');
  const logsShowFiltersButton = document.getElementById('logsShowFiltersButton');
  const paginationContainer = document.getElementById('pagination');

  const keywordFilter = document.getElementById('keywordFilter');
  const areaFilter = document.getElementById('areaFilter');
  const genreFilter = document.getElementById('genreFilter');
  const yearFilter = document.getElementById('yearFilter');
  const monthFilter = document.getElementById('monthFilter');
  const sortFilter = document.getElementById('sortFilter');
  const pageSizeSelect = document.getElementById('pageSize');

  const searchButton = document.getElementById('searchButton');
  const resetButton = document.getElementById('resetButton');

  const pager = new Pagination(10);
  const mobileQuery = window.matchMedia('(max-width: 768px)');
  const dataSources = [PRIMARY_DATA_SOURCE];

  let allRecords = [];
  let searchApplied = false;
  let currentResults = [];

  // ▼ 各データファイルを読み込んで検索画面を開始する処理
  try {
    const configResponse = await fetch(`${BASE_URL}/data/external_members.json`);
    if (!configResponse.ok) throw new Error('external_members.json');
    const externalMembers = await configResponse.json();
    if (!Array.isArray(externalMembers)) {
      throw new Error('external_members.json must contain an array.');
    }

    externalMembers.forEach(member => {
      dataSources.push({
        id: member.id,
        label: member.display_name,
        fileName: member.json_filename,
        bgColor: member.badge_bg_color,
        textColor: member.badge_text_color
      });
    });

    if (pageDescription) {
      const labels = dataSources.map(source => source.label).join('、');
      pageDescription.textContent = `「${labels}の山行記録を横断検索できます。」`;
    }

    if (sourceCheckboxGroup) {
      dataSources.forEach(source => {
        const label = document.createElement('label');
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.name = 'dataSource';
        checkbox.value = source.id;
        checkbox.checked = true;
        label.append(checkbox, ` ${source.label}`);
        sourceCheckboxGroup.appendChild(label);
      });
    }

    const recordsBySource = await Promise.all(dataSources.map(async source => {
      const response = await fetch(`${BASE_URL}/data/${source.fileName}`);
      if (!response.ok) throw new Error(source.fileName);
      const records = await response.json();
      return records.map(item => normalizeRecord(item, source.id));
    }));

    allRecords = recordsBySource.flat();
    initialize();
  } catch (error) {
    console.error(error);
    logsList.innerHTML = '<p>データの読み込みに失敗しました。</p>';
  }

  // ▼ データの形式をそろえる処理
  function normalizeRecord(item, source) {
    return {
      ...item,
      source,
      year: item.date_s ? item.date_s.substring(0, 4) : '',
      month: item.date_s ? item.date_s.substring(5, 7) : ''
    };
  }

  // ▼ 検索画面の初期設定と操作イベントを登録する処理
  function initialize() {
    populateFilters();

    setupPageSize(pageSizeSelect, pager, () => {
      pager.setPage(1);
      renderResults();
    });

    searchButton.addEventListener('click', () => {
      searchApplied = true;
      pager.setPage(1);
      renderResults();
    });

    resetButton.addEventListener('click', resetAndShowFilters);
    logsShowFiltersButton.addEventListener('click', () => {
      searchApplied = false;
      syncSearchPanelVisibility();
    });

    sortFilter.addEventListener('change', () => {
      pager.setPage(1);
      renderResults();
    });

    if (mobileQuery.addEventListener) {
      mobileQuery.addEventListener('change', syncSearchPanelVisibility);
    } else if (mobileQuery.addListener) {
      mobileQuery.addListener(syncSearchPanelVisibility);
    }

    renderResults();
  }

  // ▼ 条件をリセットして検索欄を表示する処理
  function resetAndShowFilters() {
    resetFilters();
    searchApplied = false;
    pager.setPage(1);
    renderResults();
  }

  // ▼ 検索後の画面で検索欄と条件要約を切り替える処理
  function syncSearchPanelVisibility() {
    const isMobile = mobileQuery.matches;
    const shouldHidePanel = Boolean(searchApplied && isMobile);
    const shouldShowSummary = Boolean(searchApplied && isMobile && shouldHidePanel);

    if (logsFilterPanel) {
      logsFilterPanel.hidden = shouldHidePanel;
    }

    if (logsPage) {
      logsPage.classList.toggle('is-search-active', shouldHidePanel);
    }

    if (logsConditionBar) {
      logsConditionBar.hidden = !shouldShowSummary;
    }

    if (logsConditionSummary) {
      const summaryParts = getConditionSummaryParts();
      logsConditionSummary.textContent = summaryParts.length ? summaryParts.join(' / ') : '条件指定なし';
      logsConditionSummary.hidden = !(shouldShowSummary && summaryParts.length);
    }
  }

  // ▼ 検索条件を初期状態に戻す処理
  function resetFilters() {
    keywordFilter.value = '';
    areaFilter.value = '';
    genreFilter.value = '';
    yearFilter.value = '';
    monthFilter.value = '';

    document.querySelectorAll('input[name="dataSource"]').forEach(source => {
      source.checked = true;
    });

    sortFilter.value = 'date_desc';
  }

  // ▼ データから絞り込み選択肢を作る処理
  function populateFilters() {
    populateSelect(areaFilter, getUniqueValues('area'));
    populateSelect(genreFilter, getUniqueValues('genre'));
    populateSelect(yearFilter, getUniqueValues('year'));
    populateSelect(monthFilter, getUniqueValues('month'));
  }

  // ▼ データの中から重複しない選択肢を集める処理
  function getUniqueValues(key) {
    return [...new Set(
      allRecords
        .map(item => item[key])
        .filter(Boolean)
    )].sort((a, b) => a.localeCompare(b, 'ja'));
  }

  // ▼ 選択肢をセレクトボックスに追加する処理
  function populateSelect(select, values) {
    values.forEach(value => {
      const option = document.createElement('option');
      option.value = value;
      option.textContent = value;
      select.appendChild(option);
    });
  }

  // ▼ 条件に合う結果とページ送りを画面に表示する処理
  function renderResults() {
    currentResults = sortRecords(getFilteredRecords());
    pager.setData(currentResults);

    const pageItems = pager.getCurrentPageItems();

    logsCount.textContent = `${pager.getTotalItems()}件中 ${pageItems.length}件表示`;

    logsList.innerHTML = '';

    pageItems.forEach(record => {
      logsList.appendChild(createResultCard(record));
    });

    renderPagination(pager, paginationContainer, renderResults);
    renderConditionSummary();
    syncSearchPanelVisibility();
  }

  // ▼ 選択された条件に合う山行記録を取り出す処理
  function getFilteredRecords() {
    const keyword = keywordFilter.value.trim().toLowerCase();
    const area = areaFilter.value;
    const genre = genreFilter.value;
    const year = yearFilter.value;
    const month = monthFilter.value;

    const enabledSources = [...document.querySelectorAll('input[name="dataSource"]:checked')]
      .map(source => source.value);

    return allRecords.filter(record => {
      if (!enabledSources.includes(record.source)) return false;
      if (area && record.area !== area) return false;
      if (genre && record.genre !== genre) return false;
      if (year && record.year !== year) return false;
      if (month && record.month !== month) return false;

      if (keyword) {
        const title = (record.title || '').toLowerCase();
        const summary = (record.summary || '').toLowerCase();

        if (!title.includes(keyword) && !summary.includes(keyword)) {
          return false;
        }
      }

      return true;
    });
  }

  // ▼ 検索結果を日付またはタイトル順に並べる処理
  function sortRecords(records) {
    const sorted = [...records];

    switch (sortFilter.value) {
      case 'date_asc':
        sorted.sort((a, b) => a.date_s.localeCompare(b.date_s));
        break;
      case 'title_asc':
        sorted.sort((a, b) => (a.title || '').localeCompare(b.title || '', 'ja'));
        break;
      case 'title_desc':
        sorted.sort((a, b) => (b.title || '').localeCompare(a.title || '', 'ja'));
        break;
      default:
        sorted.sort((a, b) => b.date_s.localeCompare(a.date_s));
    }

    return sorted;
  }

  // ▼ 現在の検索条件を短い説明文にする処理
  function renderConditionSummary() {
    if (!logsConditionSummary) return;

    const summaryParts = getConditionSummaryParts();
    logsConditionSummary.textContent = summaryParts.length ? summaryParts.join(' / ') : '条件指定なし';
    logsConditionSummary.hidden = !summaryParts.length;
  }

  // ▼ 選択中の条件を画面表示用の一覧にまとめる処理
  function getConditionSummaryParts() {
    const enabledSources = new Set(
      [...document.querySelectorAll('input[name="dataSource"]:checked')]
        .map(source => source.value)
    );
    const sources = dataSources
      .filter(source => enabledSources.has(source.id))
      .map(source => source.label);

    const summaryParts = [];

    if (sources.length !== dataSources.length) {
      summaryParts.push(`対象データ: ${sources.length ? sources.join(' / ') : 'なし'}`);
    }

    if (keywordFilter.value.trim()) {
      summaryParts.push(`キーワード: ${keywordFilter.value.trim()}`);
    }

    if (areaFilter.value) {
      summaryParts.push(`エリア: ${areaFilter.value}`);
    }

    if (genreFilter.value) {
      summaryParts.push(`ジャンル: ${genreFilter.value}`);
    }

    if (yearFilter.value) {
      summaryParts.push(`年: ${yearFilter.value}`);
    }

    if (monthFilter.value) {
      summaryParts.push(`月: ${monthFilter.value}`);
    }

    if (sortFilter.value !== 'date_desc') {
      summaryParts.push(`並び順: ${getSortLabel(sortFilter.value)}`);
    }

    return summaryParts;
  }

  // ▼ 並び順の値を読みやすい名前に変換する処理
  function getSortLabel(value) {
    switch (value) {
      case 'date_asc':
        return '日付昇順';
      case 'title_asc':
        return 'タイトル昇順';
      case 'title_desc':
        return 'タイトル降順';
      default:
        return '日付降順';
    }
  }

  // ▼ 長い概要文をカード表示用に短くする処理
  function truncateSummary(text) {
    if (!text) return '';
    return text.length > 100 ? `${text.substring(0, 100)}…` : text;
  }

  // ▼ 山行記録1件分の検索結果カードを作る処理
  function createResultCard(record) {
    const sourceConfig = dataSources.find(source => source.id === record.source);

    const card = document.createElement('a');

    card.href = record.yamareco_url;
    card.target = '_blank';
    card.rel = 'noopener noreferrer';
    card.className = 'log-card';
    if (sourceConfig) {
      card.style.setProperty('--source-bg', sourceConfig.bgColor);
      card.style.setProperty('--source-color', sourceConfig.textColor);
    }

    card.innerHTML = `
      <div class="log-card-content card-content-standard">
        <div class="log-card-source card-source-label">${sourceConfig ? sourceConfig.label : record.source}</div>
        <h2 class="log-card-title card-title-standard">${record.title || ''}</h2>
        <div class="log-card-meta card-meta-standard">
          ${record.date_s || ''}
          ｜ ${record.area || ''}
          ｜ ${record.genre || ''}
        </div>
        <p class="log-card-summary card-text-standard">
          ${truncateSummary(record.summary)}
        </p>
      </div>
    `;

    return card;
  }

});
