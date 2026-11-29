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

  function populateFilters() {
    populateSelect(areaFilter, getUniqueValues('recordArea'));
    populateSelect(genreFilter, getUniqueValues('recordGenre'));
    populateSelect(yearFilter, getUniqueValues('recordDate', value => value.slice(0, 4)));
  }

  function getUniqueValues(key, mapper) {
    const values = cards
      .map(card => mapper ? mapper(card.dataset[key] || '') : card.dataset[key])
      .filter(Boolean);

    return [...new Set(values)].sort((a, b) => b.localeCompare(a, 'ja'));
  }

  function populateSelect(select, values) {
    values.forEach(value => {
      const option = document.createElement('option');
      option.value = value;
      option.textContent = value;
      select.appendChild(option);
    });
  }

  function resetFilters() {
    areaFilter.value = '';
    genreFilter.value = '';
    yearFilter.value = '';
  }
  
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
