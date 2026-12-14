/* ■ ファイルの概要（このJSの役割・読み込まれるページ・操作するHTML要素） */
// トップページの総アクセス数をGoatCounterから取得し、#site-total-viewsに表示します。
// ▼ サイト全体の総アクセス数を取得して表示する処理
document.addEventListener('DOMContentLoaded', async () => {

  const counter = document.getElementById('site-total-views');
  if (!counter) return;

  try {
    const response = await fetch('https://hiro-san.goatcounter.com/counter/TOTAL.json');
    if (!response.ok) {
      throw new Error(`総アクセス数の取得に失敗しました: HTTP ${response.status}`);
    }

    const data = await response.json();
    const count = Number(data.count);
    if (!Number.isFinite(count) || count < 0) {
      throw new Error('GoatCounterから有効な総アクセス数が返されませんでした。');
    }

    counter.textContent = count.toLocaleString('ja-JP');
  } catch (error) {
    console.error('総アクセス数を表示できませんでした。', error);
  }

});
