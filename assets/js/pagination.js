/* ■ ファイルの概要（このJSの役割・読み込まれるページ・操作するHTML要素） */
// 山行一覧・山行検索ページで、表示件数や現在ページを管理し、ページ送りボタンを作ります。
// 操作する要素は表示件数のセレクトボックスとページ送りの表示領域です。
// ▼ ページ番号と表示データを管理する処理
class Pagination {

  constructor(pageSize = 10) {

    this.pageSize = pageSize;
    this.currentPage = 1;
    this.data = [];

  }

  setData(data) {

    this.data = Array.isArray(data) ? data : [];

    const totalPages = this.getTotalPages();

    if (this.currentPage > totalPages) {
      this.currentPage = totalPages || 1;
    }

  }

  setPage(page) {

    const totalPages = this.getTotalPages();

    if (totalPages === 0) {
      this.currentPage = 1;
      return;
    }

    if (page < 1) page = 1;
    if (page > totalPages) page = totalPages;

    this.currentPage = page;

  }

  setPageSize(size) {

    this.pageSize = Number(size) || 10;
    this.currentPage = 1;

  }

  getCurrentPageItems() {

    const start = (this.currentPage - 1) * this.pageSize;

    return this.data.slice(
      start,
      start + this.pageSize
    );

  }

  getTotalPages() {

    return Math.ceil(
      this.data.length / this.pageSize
    );

  }

  getCurrentPage() {

    return this.currentPage;

  }

  getPageSize() {

    return this.pageSize;

  }

  getTotalItems() {

    return this.data.length;

  }

}

window.Pagination = Pagination;

// ▼ 表示件数の選択肢を作り、変更時の処理を登録する処理
/**
 * 表示件数セレクトボックスを初期化する
 *
 * @param {HTMLSelectElement} selectElement 表示件数<select>
 * @param {Pagination} pager Paginationインスタンス
 * @param {Function} onChange 表示件数変更時のコールバック
 */
function setupPageSize(selectElement, pager, onChange, updatePager = true) {

  const pageSizes = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50];

  // option生成
  selectElement.innerHTML = "";

  pageSizes.forEach(size => {

    const option = document.createElement("option");

    option.value = size;
    option.textContent = `${size}件`;

    selectElement.appendChild(option);

  });

  // 現在の表示件数を反映
  selectElement.value = String(pager.getPageSize());

  // 変更イベント
  selectElement.addEventListener("change", (event) => {

    const pageSize = Number(event.target.value);

    if (updatePager) {
      pager.setPageSize(pageSize);
    }

    if (typeof onChange === "function") {
      onChange();
    }

  });

}

window.setupPageSize = setupPageSize;

// ▼ ページ送りボタンを作り、選択ページの結果を再表示する処理
/**
 * ページネーションを描画する
 *
 * @param {Pagination} pager Paginationインスタンス
 * @param {HTMLElement} container ページネーション表示先
 * @param {Function} onPageChange ページ変更時のコールバック
 */
function renderPagination(pager, container, onPageChange) {

  if (!container) return;

  container.innerHTML = '';

  const totalPages = pager.getTotalPages();

  if (totalPages <= 1) return;

  const current = pager.getCurrentPage();

  const EDGE_COUNT = 5;
  const SIDE_COUNT = 1;

  // ▼ クリック時にページを移動するボタンを作る処理
  function createButton(label, page, disabled = false, active = false) {

    const button = document.createElement('button');

    button.textContent = label;
    button.type = 'button';
    button.className = 'pagination-btn';

    if (active) {
      button.classList.add('active');
      button.setAttribute('aria-current', 'page');
    }

    if (disabled) {
      button.disabled = true;
      return button;
    }

    button.addEventListener('click', () => {

      pager.setPage(page);
      onPageChange();

    });

    return button;

  }

	function createDots() {

  const dots = document.createElement('span');

  dots.className = 'pagination-dots';
  dots.textContent = '⋯';

  return dots;

}
  
  // ▼ 最初・前・次・最後のページへ移動するボタンを配置する処理
  container.appendChild(
  createButton('«', 1, current === 1)
　);

  container.appendChild(
  createButton('‹', current - 1, current === 1)
  );

  const maxVisiblePages = 10;

if (totalPages <= maxVisiblePages) {

  // ▼ ページ数が少ない場合はすべてのページ番号を表示する処理
  for (let page = 1; page <= totalPages; page++) {

    container.appendChild(
      createButton(
        page,
        page,
        false,
        page === current
      )
    );

  }

} else {

// ▼ ページ数が多い場合は現在地の近くと端のページだけを表示する処理
// 先頭ページ
container.appendChild(
  createButton(
    1,
    1,
    false,
    current === 1
  )
);


let startPage;
let endPage;

if (current <= EDGE_COUNT - 1) {

  startPage = 2;
  endPage = Math.min(5, totalPages - 1);

} else if (current >= totalPages - (EDGE_COUNT - 2)) {

  startPage = Math.max(2, totalPages - 4);
  endPage = totalPages - 1;

} else {

  startPage = current - SIDE_COUNT;
	
  endPage = current + SIDE_COUNT;

}

// 左側の ... が必要な場合
if (startPage > 2) {

  container.appendChild(
    createDots()
  );

}


for (let page = startPage; page <= endPage; page++) {

  container.appendChild(
    createButton(
      page,
      page,
      false,
      page === current
    )
  );

}
	
// 右側の ... が必要な場合
if (endPage < totalPages - 1) {

  container.appendChild(
    createDots()
  );

}

// 最終ページ
container.appendChild(
  createButton(
    totalPages,
    totalPages,
    false,
    current === totalPages
  )
);

}   // else の終了

container.appendChild(
  createButton(
    '›',
    current + 1,
    current === totalPages
  )
);

container.appendChild(
  createButton(
    '»',
    totalPages,
    current === totalPages
  )
);

}   // renderPagination の終了

window.renderPagination = renderPagination; 
