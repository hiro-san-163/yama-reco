/* ■ ファイルの概要（このJSの役割・読み込まれるページ・操作するHTML要素） */
// トップページで、新着山行カード内の写真の縦横比を調べ、縦長・正方形用の見た目を設定します。
// 操作する要素は .home-record-image 内の img 要素です。
// ▼ 写真の縦横比を反映する処理
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.home-record-image img').forEach((image) => {
    const updateImageRatio = () => {
      const imageFrame = image.closest('.home-record-image');
      if (!imageFrame || !image.naturalWidth || !image.naturalHeight) return;

      imageFrame.classList.toggle('is-square', image.naturalWidth <= image.naturalHeight);
    };

    image.addEventListener('load', updateImageRatio);
    if (image.complete) updateImageRatio();
  });
});
