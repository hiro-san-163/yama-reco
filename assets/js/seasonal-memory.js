/* ■ ファイルの概要（HOMEで、閲覧日と同じ頃の過去の山行記録を1件表示） */
// records_master.jsonから前後7日以内の記録を探し、季節の記憶カードを設定します。
// 操作する要素は #seasonalMemory 内の見出し、カード、画像、本文、リンクです。
const SEASONAL_MEMORY_WINDOW_DAYS = 7;

// 月日だけを共通のうるう年に置き、年末年始を含む循環日数を計算します。
function getSeasonalMemoryDayDistance(month, day, currentDate) {
  const referenceYear = 2000;
  const targetDay = Date.UTC(referenceYear, currentDate.getMonth(), currentDate.getDate());
  const recordDay = Date.UTC(referenceYear, month - 1, day);
  const difference = Math.abs(targetDay - recordDay) / 86400000;

  return Math.min(difference, 366 - difference);
}

// 今年を除く過去の記録から、月日の近さを優先して1件選びます。
function selectSeasonalMemoryRecord(records, currentDate) {
  const currentYear = currentDate.getFullYear();
  let selected = null;
  let selectedDistance = Infinity;

  records.forEach((record) => {
    const summary = typeof record.sm2 === 'string' && record.sm2.trim()
      ? record.sm2
      : record.summary;
    if (
      typeof record.tm !== 'string'
      || !record.tm.trim()
      || typeof summary !== 'string'
      || !summary.trim()
    ) {
      return;
    }

    const match = typeof record.date_s === 'string'
      ? record.date_s.match(/^(\d{4})-(\d{2})-(\d{2})$/)
      : null;
    if (!match) return;

    const year = Number(match[1]);
    const month = Number(match[2]);
    const day = Number(match[3]);
    const parsedDate = new Date(Date.UTC(year, month - 1, day));
    if (
      year >= currentYear
      || parsedDate.getUTCFullYear() !== year
      || parsedDate.getUTCMonth() !== month - 1
      || parsedDate.getUTCDate() !== day
    ) {
      return;
    }

    const distance = getSeasonalMemoryDayDistance(month, day, currentDate);
    if (distance > SEASONAL_MEMORY_WINDOW_DAYS) return;

    const selectedYear = selected ? Number(selected.date_s.slice(0, 4)) : 0;
    if (
      distance < selectedDistance
      || (distance === selectedDistance && year > selectedYear)
    ) {
      selected = record;
      selectedDistance = distance;
    }
  });

  return selected;
}

// 月日が最も近い記録を、HOMEの季節の記憶カードへ反映します。
document.addEventListener('DOMContentLoaded', async () => {
  const section = document.getElementById('seasonalMemory');
  if (!section) return;

  const status = document.getElementById('seasonalMemoryStatus');

  try {
    const response = await fetch(section.dataset.recordsUrl);
    if (!response.ok) {
      throw new Error(`記録JSONの読み込みに失敗しました（HTTP ${response.status}）。`);
    }

    const records = await response.json();
    if (!Array.isArray(records)) {
      throw new TypeError('記録JSONの形式が配列ではありません。');
    }

    const currentDate = new Date();
    const record = selectSeasonalMemoryRecord(records, currentDate);
    if (!record) return;

    const year = Number(record.date_s.slice(0, 4));
    const month = Number(record.date_s.slice(5, 7));
    const day = Number(record.date_s.slice(8, 10));
    const yearsAgo = currentDate.getFullYear() - year;
    const postBaseUrl = section.dataset.postBaseUrl.replace(/\/$/, '');
    const postUrl = `${postBaseUrl}/${year}/${String(month).padStart(2, '0')}/${String(day).padStart(2, '0')}/${encodeURIComponent(record.record_id)}.html`;
    const image = document.getElementById('seasonalMemoryImage');
    const summary = typeof record.sm2 === 'string' && record.sm2.trim()
      ? record.sm2
      : record.summary;
    const durationLabels = {
      1: '日帰り',
      2: '1泊2日',
      3: '2泊3日',
      4: '3泊4日',
      5: '4泊5日',
      6: '5泊6日'
    };
    const metaItems = [
      `${year}年${month}月${day}日（${yearsAgo}年前）`
    ];
    if (record.duration) {
      metaItems.push(durationLabels[record.duration] || record.duration);
    }
    if (record.area) metaItems.push(record.area);
    if (record.genre) metaItems.push(record.genre);

    document.querySelector('[data-years-ago]').textContent = String(yearsAgo);
    document.getElementById('seasonalMemoryTitle').textContent = record.title || '';
    document.getElementById('seasonalMemorySummary').textContent = summary.replace(/\s+/g, ' ').trim();
    document.getElementById('seasonalMemoryLink').href = postUrl;

    const meta = document.getElementById('seasonalMemoryMeta');
    meta.replaceChildren();
    metaItems.forEach((value, index) => {
      const item = document.createElement('span');
      item.textContent = `${index ? '｜ ' : ''}${value}`;
      meta.appendChild(item);
    });

    image.src = record.tm;
    image.alt = record.title || '山行の写真';

    document.getElementById('seasonalMemoryCard').hidden = false;
    section.hidden = false;
  } catch (error) {
    console.error('季節の記憶を表示できませんでした。', error);
    document.getElementById('seasonalMemoryHeading').textContent = '季節の記憶';
    status.textContent = '過去の山行記録を読み込めませんでした。';
    section.hidden = false;
  }
});
