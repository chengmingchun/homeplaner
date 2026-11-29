const key = 'homeplaner.budget.v1';
const categories = ['施工与主材', '定制柜体', '暖通', '厨卫设备', '家电', '家具与软装', '其他', '露台', '智能与网络'];
// Rank records for presentation without changing localStorage entries or payments.
const priorityGroups = [{"title":"01 · 基础施工与必要设施","hint":"基础工程与需提前预留安装尺寸的项目","ids":["half","tile","custom","hvac","wash-install","bath-fixtures","heater","heater-bath","hob","tub","construction","finishes","doors","kitchen-cabinets","living-cabinets","wardrobes","kitchen-appliances","baths","network"]},{"title":"02 · 基础入住与预备金","hint":"满足基本入住需求、保留应急空间","ids":["fridge","washer","lighting","furniture","reserve","dryer","seating","beds","inspection"]},{"title":"03 · 舒适升级与可后买设备","hint":"入住后可分批添置、避免集中支出","ids":["dishwasher","water-filter","small-kitchen","tv","robot","rack","outdoor"]},{"title":"04 · 智能家居与小哆啦","hint":"后期升级；施工阶段仍需保留供电及网络预埋","ids":["smart","smart-colmo","smart-hub","smart-display","smart-local-model"]}];
const priorityIdOrder = priorityGroups.flatMap(group => group.ids);
function priorityGroup(item) {
  const found = priorityGroups.findIndex(group => group.ids.includes(item.id));
  if (found >= 0) return found;
  if (['施工与主材', '定制柜体', '暖通', '厨卫设备'].includes(item.category)) return 0;
  if (['家电', '家具与软装', '其他'].includes(item.category)) return 1;
  if (item.category === '露台') return 2;
  return 3;
}
function orderedItems(items) {
  const rank = item => {
    const index = priorityIdOrder.indexOf(item.id);
    return index < 0 ? Number.MAX_SAFE_INTEGER : index;
  };
  return [...items].sort((a, b) => priorityGroup(a) - priorityGroup(b) || rank(a) - rank(b));
}
const statuses = {
  pending: '待询价', estimate: '暂估', quote: '已询价',
  selected: '已选定', partial: '部分付款', paid: '已付清',
};
const seedRevision = 2;
const smartOptions = [
  ['smart-colmo', 'COLMO · 暖通与家电控制', '智能与网络', null, 'pending', '向厂家核对一拖六各区的线控器、联网模块、网关和调试费。已包含在暖通报价的部分不重复计入。满 ¥60,000 赠标称 ¥6,000 的方案暂记为赠品。'],
  ['smart-hub', 'Home Assistant · 开源中枢（选配）', '智能与网络', null, 'pending', '可先用计划中的 Mac mini 验证，视常开需求再看独立主机。米家用小米官方集成，COLMO 逐台验证美的集成能读取和控制的功能。'],
  ['smart-display', '「小哆啦」· 墙面大屏（选配）', '智能与网络', null, 'pending', '玄关或餐边柜择一预留电源和网口。旧平板可先试用，单记屏幕、支架及供电费用。'],
  ['smart-local-model', 'Ollama · 本地小模型（选配）', '智能与网络', null, 'pending', '后续接入 Home Assistant Assist。已有设备先测试，额外主机或语音终端按需单列。'],
];
const seed = [
  ['hvac', '中央空调与新风 · 一拖六', '暖通', 50000, 'quote', 'COLMO 新象 Pro 口头报价 ¥50,000。日立、东芝各 ¥49,000，大金 ¥56,000。样机另询。'],
  ['smart', '米家 · 灯光、窗帘与传感器', '智能与网络', 15000, 'estimate', '沿用原预算。开关、窗帘电机、传感器及所需网关分项询价，和 COLMO 暖通、家电并行。'],
  ...smartOptions,
  ['network', '有线网络与无线 AP', '智能与网络', null, 'pending', '网线、交换机、AP 点位与弱电箱。'],
  ['fridge', '十字门冰箱', '家电', 4999, 'estimate', '共享预算中的东芝 520 L 报价。模型按 COLMO 十字门预留，实际采购型号与报价待确认。'],
  ['tv', '客厅电视 · 小米 S85', '家电', 4420, 'estimate', '共享预算暂估。'],
  ['washer', 'COLMO 洗衣机', '家电', null, 'pending', '餐边柜左侧，待定型号。'],
  ['dryer', 'COLMO 烘干机', '家电', null, 'pending', '餐边柜右侧，待定型号。'],
  ['robot', '扫拖机器人', '家电', null, 'pending', '次卫外台盆下方预留。'],
  ['heater', 'COLMO 16 升燃气热水器', '厨卫设备', null, 'pending', '厨房明装，参照 JSQ30-CSE316-HS1。整机、安装辅材和排烟分别问价。'],
  ['kitchen-appliances', '洗碗机、灶具与烟机', '厨卫设备', null, 'pending', '一起核对开孔及安装需求。'],
  ['baths', '两卫洁具与浴缸', '厨卫设备', null, 'pending', '含台盆、马桶、淋浴和主卫浴缸。'],
  ['construction', '基础施工与辅材', '施工与主材', null, 'pending', '水电、防水、墙顶面施工及辅材。'],
  ['finishes', '地砖、墙砖及铺贴', '施工与主材', null, 'pending', '含客餐厅通铺。'],
  ['doors', '门、玻璃隔断与五金', '施工与主材', null, 'pending', '含厨房和电竞间推拉门。'],
  ['kitchen-cabinets', '厨房柜体、台面与岛台', '定制柜体', null, 'pending', '按 U 型分区及承重墙包柜核价。'],
  ['living-cabinets', '电视墙、入户柜与餐边柜', '定制柜体', null, 'pending', '含隐形门、八百库饰面和洗烘间抽屉。'],
  ['wardrobes', '卧室柜体与电竞间收纳', '定制柜体', null, 'pending', '衣柜、梳妆台、桌面及收纳。'],
  ['seating', '客厅沙发与单人椅', '家具与软装', null, 'pending', 'L 型沙发与单人躺椅。'],
  ['beds', '床、床垫及活动家具', '家具与软装', null, 'pending', '主卧与次卧家具。'],
  ['lighting', '照明、窗帘与软装', '家具与软装', null, 'pending', '灯具、窗帘和软装购置。'],
  ['outdoor', '露台桌椅与花箱', '露台', null, 'pending', '户外桌椅及移动花箱。'],
  ['inspection', '设计、测量与验收检测', '其他', null, 'pending', '按实际委托和检测范围记录。'],
];

const $ = id => document.getElementById(id);
const itemDialog = $('item-dialog');
const settingsDialog = $('settings-dialog');
const itemForm = $('item-form');
const settingsForm = $('settings-form');
const categoryFilter = $('category');
const formatter = new Intl.NumberFormat('zh-CN', {
  style: 'currency', currency: 'CNY', minimumFractionDigits: 0, maximumFractionDigits: 2,
});
const money = cents => cents === null ? '—' : formatter.format(cents / 100);
const cents = input => input.value === '' ? null : Math.round(input.valueAsNumber * 100);
const yuan = amount => amount === null ? '' : amount / 100;
const amount = item => Math.max(item.planned ?? 0, item.paid ?? 0);
const sumEstimated = items => items.reduce((total, item) => total + amount(item), 0);
const previousDetails = new Map([
  ['smart', ['全屋智能 · 米家', '暂留原配置。COLMO 满 ¥60,000 赠标称 ¥6,000 的智能方案，赠品暂不冲减现金支出。']],
  ['heater', ['COLMO 厨房热水器', '品牌已暂选，安装方案待核实。']],
]);

function makeSeedItem([id, name, category, planned, status, note]) {
  return {
    id, name, category, planned: planned === null ? null : planned * 100, paid: null, status, note,
  };
}

function initialState() {
  const items = seed.map(makeSeedItem);
  return {seedRevision, target: 30000000, unallocated: 36070000 - sumEstimated(items), items};
}

function refreshSeedDetails(data) {
  if (data.seedRevision >= seedRevision) return data;
  const items = data.items.map(item => {
    const prior = previousDetails.get(item.id);
    if (!prior) return item;
    const [, name, , , , note] = seed.find(row => row[0] === item.id);
    return {
      ...item,
      name: item.name === prior[0] ? name : item.name,
      note: item.note === prior[1] ? note : item.note,
    };
  });
  const additions = smartOptions.map(makeSeedItem)
    .filter(option => !items.some(item => item.id === option.id || item.name === option.name));
  const smartIndex = items.findIndex(item => item.id === 'smart');
  items.splice(smartIndex < 0 ? items.length : smartIndex + 1, 0, ...additions);
  return {...data, seedRevision, items};
}

function readState(raw) {
  const data = JSON.parse(raw);
  const nonnegative = value => Number.isSafeInteger(value) && value >= 0;
  const validAmount = value => value === null || nonnegative(value);
  if (!data || !nonnegative(data.target) || !nonnegative(data.unallocated) || !Array.isArray(data.items)) return null;
  const validItems = data.items.every(item => item && typeof item.id === 'string' &&
    typeof item.name === 'string' && typeof item.note === 'string' && categories.includes(item.category) &&
    Object.hasOwn(statuses, item.status) && validAmount(item.planned) && validAmount(item.paid));
  return validItems ? refreshSeedDetails(data) : null;
}

function loadState() {
  try {
    return readState(localStorage.getItem(key)) ?? initialState();
  } catch {
    $('save-status').textContent = '暂时无法读取浏览器保存的台账。';
    return initialState();
  }
}

let state = loadState();
let editingId = null;

function setState(next) {
  state = next;
  try {
    localStorage.setItem(key, JSON.stringify(state));
    $('save-status').textContent = '';
  } catch {
    $('save-status').textContent = '浏览器暂时无法保存，离开前请导出 CSV。';
  }
  render();
}

function textCell(row, value, className) {
  const cell = row.insertCell();
  cell.className = className;
  cell.textContent = value;
  return cell;
}

function makeRow(item) {
  const row = document.createElement('tr');
  row.setAttribute('role', 'row');
  const detail = textCell(row, '', 'item');
  const title = document.createElement('strong');
  title.textContent = item.name;
  detail.append(title);
  if (item.note) {
    const note = document.createElement('small');
    note.textContent = item.note;
    detail.append(note);
  }
  textCell(row, item.category, 'note-category');
  textCell(row, money(item.planned), 'amount').dataset.label = '预计金额';
  textCell(row, money(item.paid), 'amount').dataset.label = '已付金额';
  const status = document.createElement('span');
  status.className = 'state';
  status.textContent = statuses[item.status];
  status.dataset.state = item.status;
  textCell(row, '', 'status-cell').append(status);
  const edit = document.createElement('button');
  edit.type = 'button';
  edit.className = 'control';
  edit.textContent = '编辑';
  edit.setAttribute('aria-label', '编辑 ' + item.name);
  edit.addEventListener('click', () => openItem(item));
  textCell(row, '', 'edit-cell').append(edit);
  for (const cell of row.cells) cell.setAttribute('role', 'cell');
  return row;
}

function render() {
  const {target, unallocated, items} = state;
  const itemized = sumEstimated(items);
  const forecast = unallocated + itemized;
  const payments = items.filter(item => item.paid !== null);
  const variance = target - forecast;
  $('target').textContent = money(target);
  $('forecast').textContent = money(forecast);
  $('paid').textContent = money(payments.length ? payments.reduce((sum, item) => sum + item.paid, 0) : null);
  $('variance-label').textContent = variance < 0 ? '预计超预算' : '预计预算余额';
  $('variance').textContent = money(Math.abs(variance));
  $('variance').classList.toggle('over', variance < 0);
  $('itemized').textContent = money(itemized);
  $('unallocated').textContent = money(unallocated);
  const category = categoryFilter.value;
  const visible = category ? items.filter(item => item.category === category) : items;
  const rows = [];
  for (let groupIndex = 0; groupIndex < priorityGroups.length; groupIndex++) {
    const grouped = orderedItems(visible.filter(item => priorityGroup(item) === groupIndex));
    if (!grouped.length) continue;
    const separator = document.createElement('tr');
    separator.className = 'priority-heading';
    const heading = document.createElement('th');
    heading.colSpan = 6;
    heading.scope = 'rowgroup';
    heading.textContent = priorityGroups[groupIndex].title;
    separator.append(heading);
    rows.push(separator, ...grouped.map(makeRow));
  }
  $('items').replaceChildren(...rows);
  $('empty').hidden = visible.length !== 0;
  $('filter-total').textContent = category ? `${visible.length} 项 · 预计 ${money(sumEstimated(visible))}` : `${visible.length} 项`;
}

const fields = itemForm.elements;
for (const category of categories) {
  fields.category.add(new Option(category, category));
  categoryFilter.add(new Option(category, category));
}
for (const [value, label] of Object.entries(statuses)) fields.status.add(new Option(label, value));
const errorMessage = itemForm.querySelector('.form-error');

function showError(message) {
  errorMessage.textContent = message;
  errorMessage.hidden = !message;
}

function openItem(item) {
  editingId = item?.id ?? null;
  $('item-title').textContent = item ? '编辑开支' : '新增开支';
  $('remove-item').hidden = !item;
  fields.namedItem('name').value = item?.name ?? '';
  fields.category.value = item?.category ?? (categoryFilter.value || categories[0]);
  fields.status.value = item?.status ?? 'pending';
  fields.planned.value = yuan(item?.planned ?? null);
  fields.paid.value = yuan(item?.paid ?? null);
  fields.note.value = item?.note ?? '';
  fields.useReserve.checked = Boolean(item && item.planned === null && state.unallocated > 0);
  showError('');
  itemDialog.showModal();
}

itemForm.addEventListener('submit', event => {
  event.preventDefault();
  const prior = state.items.find(item => item.id === editingId);
  if (editingId && !prior) return showError('这笔开支已在其他标签页删除。');
  const name = fields.namedItem('name').value.trim();
  if (!name) return showError('请填写项目名。');
  const planned = cents(fields.planned);
  const change = (planned ?? 0) - (prior?.planned ?? 0);
  const unallocated = state.unallocated - (fields.useReserve.checked ? change : 0);
  if (unallocated < 0) return showError('待拆分预算不足。可改小预计金额，或取消从待拆分预算划入。');
  const item = {
    id: editingId ?? crypto.randomUUID(), name, category: fields.category.value,
    status: fields.status.value, planned, paid: cents(fields.paid), note: fields.note.value.trim(),
  };
  const items = prior ? state.items.map(row => row.id === item.id ? item : row) : [...state.items, item];
  if (categoryFilter.value && categoryFilter.value !== item.category) categoryFilter.value = item.category;
  setState({...state, unallocated, items});
  itemDialog.close();
});

$('remove-item').addEventListener('click', () => {
  const item = state.items.find(row => row.id === editingId);
  if (!item) return showError('这笔开支已在其他标签页删除。');
  if (!window.confirm(`删除「${item.name}」？这笔金额也会从开支合计中移除。`)) return;
  setState({...state, items: state.items.filter(row => row.id !== item.id)});
  itemDialog.close();
});

$('settings').addEventListener('click', () => {
  settingsForm.elements.target.value = yuan(state.target);
  settingsForm.elements.unallocated.value = yuan(state.unallocated);
  settingsDialog.showModal();
});
settingsForm.addEventListener('submit', event => {
  event.preventDefault();
  setState({...state, target: cents(settingsForm.elements.target),
    unallocated: cents(settingsForm.elements.unallocated)});
  settingsDialog.close();
});

function csvCell(value) {
  const text = typeof value === 'string' && /^[\s]*[=+@-]|^[\t\r\n]/.test(value) ? "'" + value : String(value);
  return '"' + text.replaceAll('"', '""') + '"';
}

$('download').addEventListener('click', () => {
  const rows = [
    ['项目', '分类', '预计金额（元）', '已付金额（元）', '状态', '备注'],
    ...orderedItems(state.items).map(item => [item.name, item.category, yuan(item.planned), yuan(item.paid), statuses[item.status], item.note]),
    ['待拆分预算', '', yuan(state.unallocated), '', '', '计入预计总额'],
    ['控制目标', '', yuan(state.target), '', '', ''],
    ['预计总额', '', yuan(state.unallocated + sumEstimated(state.items)), '', '', ''],
  ];
  const csv = '\ufeff' + rows.map(row => row.map(csvCell).join(',')).join('\r\n');
  const url = URL.createObjectURL(new Blob([csv], {type: 'text/csv;charset=utf-8'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = '2-21101-装修台账.csv';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

$('refresh-github').addEventListener('click', async () => {
  if (!window.confirm('重新载入 GitHub 主账将覆盖本浏览器未同步的台账修改。建议先导出 CSV 备份，确定继续吗？')) return;
  try {
    const response = await fetch('./ledger/official.json', {cache: 'no-store'});
    if (!response.ok) throw new Error('HTTP ' + response.status);
    const next = readState(await response.text());
    if (!next) throw new Error('主账文件格式不匹配');
    setState(next);
    $('save-status').textContent = '';
  } catch (error) {
    console.error('Failed to refresh GitHub budget', error);
    $('save-status').textContent = '读取 GitHub 主账失败，未覆盖当前本地台账。';
  }
});

for (const button of document.querySelectorAll('[data-close]')) {
  button.addEventListener('click', () => button.closest('dialog').close());
}
$('add-item').addEventListener('click', () => openItem());
categoryFilter.addEventListener('change', render);
window.addEventListener('storage', event => {
  if (event.key === key) {
    state = loadState();
    render();
  }
});
// Read-only shared baseline from GitHub Pages. Never overwrite a browser's unsynced edits.
async function loadGitHubBaselineIfFresh() {
  try {
    if (localStorage.getItem(key) !== null) {
      $('save-status').textContent = '';
      return;
    }
    const response = await fetch('./ledger/official.json', {cache: 'no-store'});
    if (!response.ok) throw new Error('GitHub baseline HTTP ' + response.status);
    const baseline = readState(await response.text());
    if (!baseline) throw new Error('GitHub baseline schema mismatch');
    // If the user edited during loading, respect their local version.
    if (localStorage.getItem(key) !== null) return;
    state = baseline;
    render();
    $('save-status').textContent = '';
  } catch (error) {
    console.warn('Repository budget unavailable, using built-in fallback', error);
    $('save-status').textContent = '未能读取 GitHub 主账，当前为网页内置旧版初始预算；以 GitHub ledger 为准。';
  }
}

render();
loadGitHubBaselineIfFresh();
