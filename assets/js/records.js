/* ■ ファイルの概要（このJSの役割・読み込まれるページ・操作するHTML要素） */
// 山行記録一覧ページ（records/index.html）で、記事カードを条件で絞り込み、件数とページ送りを表示します。
// 絞り込みフォーム、記事カード一覧、条件要約、件数表示、ページ送りを操作します。
// ▼ 一覧ページの要素と絞り込み状態を準備する処理
document.addEventListener('DOMContentLoaded', () => {

 const cards = Array.from(
  document.querySelectorAll('#recordsList .record-card-link'));
  const recordsPage = document.querySelector('.records-page');
  const recordsFilterPanel = document.getElementById('recordsFilterPanel');
  const recordsConditionBar = document.getElementById('recordsConditionBar');
  const recordsConditionSummary = document.getElementById('recordsConditionSummary');

  const areaFilter = document.getElementById('areaFilter');
  const genreFilter = document.getElementById('genreFilter');
  const yearFilter = document.getElementById('yearFilter');
  const pageSizeSelect = document.getElementById('pageSize');
  const searchButton = document.getElementById('searchButton');
  const recordsResetButton = document.getElementById('recordsResetButton');
  const recordsFilterResetButton = document.getElementById('recordsFilterResetButton');

  const recordsList = document.getElementById('recordsList');
  const recordsCount = document.getElementById('recordsCount');
  const emptyMessage = document.getElementById('recordEmptyMessage');
  const paginationContainer = document.getElementById('pagination');

  const pager = new Pagination(10);
  const mobileQuery = window.matchMedia('(max-width: 768px)');

  let searchApplied = false;

  // sessionStorageから復元するページ番号
  let restoredPage = null;

  // ▼ 絞り込み候補やイベントを準備し、初期結果を表示する処理
  initialize();

  function initialize() {
    populateFilters();

    setupPageSize(pageSizeSelect, pager, undefined, false);
   
  if (sessionStorage.getItem('restoreRecordsSearch') === 'true') {

  restoreSearchState();

  sessionStorage.removeItem('restoreRecordsSearch');

}
    searchButton.addEventListener('click', () => {
      searchApplied = true;
      pager.setPageSize(Number(pageSizeSelect.value));
      pager.setPage(1);
      renderResults();
      saveSearchState();
    });

    const resetSearch = () => {
      resetFilters();

      searchApplied = false;
      pager.setPageSize(Number(pageSizeSelect.value));
      pager.setPage(1);
      renderResults();
      saveSearchState();
    };

    recordsResetButton.addEventListener('click', resetSearch);
    recordsFilterResetButton.addEventListener('click', resetSearch);

    if (mobileQuery.addEventListener) {
      mobileQuery.addEventListener(
       'change', 
       syncPanelVisibility);
     
    } else if (mobileQuery.addListener) {
      mobileQuery.addListener(syncPanelVisibility);
    }

   cards.forEach(card => {
  card.addEventListener('click', () => {
    sessionStorage.setItem(
      'restoreRecordsSearch',
      'true'
    );
  });
});
   
  renderResults();

}

// ▼ 記事カードから絞り込み候補を作る処理
  function populateFilters() {
    populateSelect(areaFilter, getUniqueValues('recordArea'));
    populateSelect(genreFilter, getUniqueValues('recordGenre'));
    populateSelect(yearFilter, getUniqueValues('recordDate', value => value.slice(0, 4)));
  }

  // ▼ 記事カードの情報から重複しない候補を集める処理
  function getUniqueValues(key, mapper) {
    const values = cards
      .map(card => mapper ? mapper(card.dataset[key] || '') : card.dataset[key])
      .filter(Boolean);

    return [...new Set(values)].sort((a, b) => b.localeCompare(a, 'ja'));
  }

  // ▼ 候補をセレクトボックスに追加する処理
  function populateSelect(select, values) {
    values.forEach(value => {
      const option = document.createElement('option');
      option.value = value;
      option.textContent = value;
      select.appendChild(option);
    });
  }

  // ▼ エリア・ジャンル・年の条件を空に戻す処理
  function resetFilters() {
    areaFilter.value = '';
    genreFilter.value = '';
    yearFilter.value = '';
  }
  
  // ▼ 条件に合う記事カードを並べ、件数とページ送りを表示する処理
  function renderResults() {
    const filtered = cards.filter(card => {
      const tags = (card.dataset.recordTags || '')
        .split(',')
        .map(tag => tag.trim());
      if (!tags.includes('山行記録')) return false;
      if (areaFilter.value && card.dataset.recordArea !== areaFilter.value) return false;
      if (genreFilter.value && card.dataset.recordGenre !== genreFilter.value) return false;
      if (yearFilter.value && card.dataset.recordDate.slice(0, 4) !== yearFilter.value) return false;
      return true;
    });

    filtered.sort((a, b) => b.dataset.recordDate.localeCompare(a.dataset.recordDate));

    pager.setData(filtered);

    if (restoredPage !== null) {
      pager.setPage(restoredPage);
      restoredPage = null;
    }

    const pageItems = pager.getCurrentPageItems();

    recordsCount.textContent = `${pager.getTotalItems()}件中 ${pageItems.length}件表示`;
    emptyMessage.hidden = pager.getTotalItems() !== 0;

    recordsList.innerHTML = '';

    pageItems.forEach(card => {
      card.hidden = false;
      recordsList.appendChild(card);
    });

    renderPagination(
      pager,
      paginationContainer,
      () => {
        renderResults();
        saveSearchState(); 
      }
    );
   
    renderConditionSummary();
    syncPanelVisibility();
  
 }

  // ▼ 選択中の絞り込み条件を画面に表示する処理
  function renderConditionSummary() {
    if (!recordsConditionSummary) return;

    const summaryParts = [];

    if (areaFilter.value) {
      summaryParts.push(`エリア: ${areaFilter.value}`);
    }

    if (genreFilter.value) {
      summaryParts.push(`ジャンル: ${genreFilter.value}`);
    }

    if (yearFilter.value) {
      summaryParts.push(`年: ${yearFilter.value}`);
    }

    const shouldShowSummary = Boolean(searchApplied && mobileQuery.matches);
    recordsConditionSummary.textContent = summaryParts.length ? summaryParts.join(' / ') : '条件指定なし';
    recordsConditionSummary.hidden = !(shouldShowSummary && summaryParts.length);
  }

  // ▼ モバイル画面で検索後のフォームと条件表示を切り替える処理
  function syncPanelVisibility() {
    const isMobile = mobileQuery.matches;
    const shouldHidePanel = Boolean(searchApplied && isMobile);
    const shouldShowSummary = Boolean(searchApplied && isMobile && shouldHidePanel);

    if (recordsFilterPanel) {
      recordsFilterPanel.hidden = shouldHidePanel;
    }

    if (recordsConditionBar) {
      recordsConditionBar.hidden = !shouldShowSummary;
    }

    if (recordsPage) {
      recordsPage.classList.toggle('is-search-active', shouldHidePanel);
    }

    if (recordsConditionSummary) {
      const summaryParts = [];

      if (areaFilter.value) {
        summaryParts.push(`エリア: ${areaFilter.value}`);
      }

      if (genreFilter.value) {
        summaryParts.push(`ジャンル: ${genreFilter.value}`);
      }

      if (yearFilter.value) {
        summaryParts.push(`年: ${yearFilter.value}`);
      }

      recordsConditionSummary.textContent = summaryParts.length ? summaryParts.join(' / ') : '条件指定なし';
      recordsConditionSummary.hidden = !(shouldShowSummary && summaryParts.length);
    }
  }

  // ▼ 現在の条件とページ番号をブラウザー内に保存する処理
  function saveSearchState() {

    const state = {

      area: areaFilter.value,
      genre: genreFilter.value,
      year: yearFilter.value,

      page: pager.getCurrentPage(),
      pageSize: pager.getPageSize()

    };

    sessionStorage.setItem(
      'recordsSearchState',
      JSON.stringify(state)
    );

  }
 
  // ▼ 保存しておいた条件とページ番号を復元する処理
  function restoreSearchState() {

    const savedState =
      sessionStorage.getItem('recordsSearchState');

    if (!savedState) return;

    const state = JSON.parse(savedState);

    areaFilter.value = state.area ?? '';
    genreFilter.value = state.genre ?? '';
    yearFilter.value = state.year ?? '';

    pageSizeSelect.value = state.pageSize ?? 10;

    pager.setPageSize(
      state.pageSize ?? 10
    );

    restoredPage = state.page ?? 1;

    searchApplied = true;

  }

});
