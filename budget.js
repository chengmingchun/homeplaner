const key = 'homeplaner.budget.v1';
const categories = ['暖通', '智能与网络', '家电', '施工与主材', '定制柜体', '家具与软装', '厨卫设备', '露台', '其他'];
const statuses = {
  pending: '待询价', estimate: '暂估', quote: '已询价',
  selected: '已选定', partial: '部分付款', paid: '已付清',
};
const seed = [
  ['hvac', '中央空调与新风 · 一拖六', '暖通', 50000, 'quote', 'COLMO 新象 Pro 口头报价 ¥50,000。日立、东芝各 ¥49,000，大金 ¥56,000。样机另询。'],
  ['smart', '全屋智能 · 米家', '智能与网络', 15000, 'estimate', '暂留原配置。COLMO 满 ¥60,000 赠标称 ¥6,000 的智能方案，赠品暂不冲减现金支出。'],
  ['network', '有线网络与无线 AP', '智能与网络', null, 'pending', '网线、交换机、AP 点位与弱电箱。'],
  ['fridge', '十字门冰箱', '家电', 4999, 'estimate', '共享预算中的东芝 520 L 报价。模型按 COLMO 十字门预留，实际采购型号与报价待确认。'],
  ['tv', '客厅电视 · 小米 S85', '家电', 4420, 'estimate', '共享预算暂估。'],
  ['washer', 'COLMO 洗衣机', '家电', null, 'pending', '餐边柜左侧，待定型号。'],
  ['dryer', 'COLMO 烘干机', '家电', null, 'pending', '餐边柜右侧，待定型号。'],
  ['robot', '扫拖机器人', '家电', null, 'pending', '次卫外台盆下方预留。'],
  ['heater', 'COLMO 厨房热水器', '厨卫设备', null, 'pending', '品牌已暂选，安装方案待核实。'],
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

function initialState() {
  const items = seed.map(([id, name, category, planned, status, note]) => ({
    id, name, category, planned: planned === null ? null : planned * 100, paid: null, status, note,
  }));
  return {target: 30000000, unallocated: 36070000 - sumEstimated(items), items};
}

function readState(raw) {
  const data = JSON.parse(raw);
  const nonnegative = value => Number.isSafeInteger(value) && value >= 0;
  const validAmount = value => value === null || nonnegative(value);
  if (!data || !nonnegative(data.target) || !nonnegative(data.unallocated) || !Array.isArray(data.items)) return null;
  const validItems = data.items.every(item => item && typeof item.id === 'string' &&
    typeof item.name === 'string' && typeof item.note === 'string' && categories.includes(item.category) &&
    Object.hasOwn(statuses, item.status) && validAmount(item.planned) && validAmount(item.paid));
  return validItems ? data : null;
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
    $('save-status').textContent = '已保存到当前浏览器。';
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
  $('items').replaceChildren(...visible.map(makeRow));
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
    ...state.items.map(item => [item.name, item.category, yuan(item.planned), yuan(item.paid), statuses[item.status], item.note]),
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
render();
