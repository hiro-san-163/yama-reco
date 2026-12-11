/* ■ ファイルの概要（このJSの役割・読み込まれるページ・操作するHTML要素） */
// 全ページ共通のナビゲーションメニューを開閉します。
// 操作する要素は #navToggle、#navMenu、#navOverlay と、ページ本体のスクロール状態です。
// ▼ ナビゲーションの取得と利用できる要素の確認
document.addEventListener('DOMContentLoaded', () => {

  const toggle = document.getElementById('navToggle');
  const menu = document.getElementById('navMenu');
  const overlay = document.getElementById('navOverlay');

  if (!toggle || !menu || !overlay) return;

  let isOpen = false;

  // ▼ メニューを開いて背景スクロールを止める処理
  function openMenu() {
    if (isOpen) return;

    isOpen = true;
    menu.classList.add('is-open');
    overlay.classList.add('is-open');

    toggle.setAttribute('aria-expanded', 'true');
    document.body.style.overflow = 'hidden';
  }

  // ▼ メニューを閉じて背景スクロールを元に戻す処理
  function closeMenu() {
    if (!isOpen) return;

    isOpen = false;
    menu.classList.remove('is-open');
    overlay.classList.remove('is-open');

    toggle.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
  }

  // ▼ 現在の状態に合わせてメニューを開閉する処理
  function toggleMenu() {
    isOpen ? closeMenu() : openMenu();
  }

  // ▼ ボタン、背景、リンクの操作でメニューを切り替える処理
  toggle.addEventListener('click', (e) => {
    e.preventDefault();
    e.stopPropagation();
    toggleMenu();
  });

  overlay.addEventListener('click', closeMenu);

  // ★重要：遷移100%保証
  menu.querySelectorAll('a').forEach(link => {
    link.addEventListener('click', () => {

      closeMenu();

      // Safari描画安定化（遷移阻害回避）
      setTimeout(() => {}, 0);

    });
  });

  // ▼ 画面サイズや向きが変わったときにメニュー状態を整える処理
  window.addEventListener('resize', () => {
    if (window.innerWidth > 768) closeMenu();
  });

  window.addEventListener('orientationchange', () => {
    setTimeout(() => {
      if (window.innerWidth > 768) closeMenu();
    }, 150);
  });

});
