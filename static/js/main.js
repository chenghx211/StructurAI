// ==================== 配置 ====================
const API_BASE = 'http://localhost:5000/api';
let currentModule = 'hash';

// ==================== 模块切换 ====================
document.querySelectorAll('.module-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const module = btn.dataset.module;
        switchModule(module);
    });
});

function switchModule(module) {
    currentModule = module;
    document.querySelectorAll('.module-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.module === module);
    });
    document.querySelectorAll('.module-content').forEach(content => {
        content.classList.toggle('active', content.id === `${module}Content`);
    });
    refreshCurrentModule();
}

async function refreshCurrentModule() {
    switch (currentModule) {
        case 'hash': await refreshHash(); break;
        case 'list': await refreshList(); break;
        case 'stack': await refreshStack(); break;
        case 'queue': await refreshQueue(); break;
        case 'tree': await refreshTree(); break;
        case 'heap': await refreshHeap(); break;
        case 'graph': await refreshGraph(); break;
    }
}

// ==================== 哈希表刷新（含配置和ASL） ====================
async function refreshHash() {
    try {
        const res = await fetch(`${API_BASE}/hash/status`);
        const data = await res.json();

        // 更新表格
        const container = document.getElementById('hashTable');
        container.innerHTML = '';
        for (let i = 0; i < data.table.length; i++) {
            const val = data.table[i];
            container.innerHTML += `<div class="hash-slot"><div style="font-size:11px;color:#888">${i}</div>
                ${val ? `<div style="font-size:20px;font-weight:bold">${val}</div>` : '<div style="font-size:20px;color:#b2bec3">∅</div>'}</div>`;
        }

        // 更新配置显示
        if (data.config) {
            const probeName = data.config.probe === 'quadratic' ? '平方探测' : '线性探测';
            document.getElementById('hashDivisor').innerText = `key % ${data.config.divisor}`;
            document.getElementById('tableSize').innerText = data.config.size;
            document.getElementById('probeType').innerText = probeName;

            const filled = data.table.filter(v => v !== null).length;
            document.getElementById('loadFactor').innerText = (filled / data.config.size).toFixed(3);
            document.getElementById('filledCount').innerText = filled;
        }

        // 更新 ASL 显示（放在 refreshHash 函数内部）
        if (data.stats) {
            const aslSuccessElem = document.getElementById('aslSuccess');
            const aslInsertElem = document.getElementById('aslInsert');
            if (aslSuccessElem) aslSuccessElem.innerText = data.stats.asl_success;
            if (aslInsertElem) aslInsertElem.innerText = data.stats.asl_insert;
        }
    } catch (e) { console.error(e); }
}

async function refreshList() {
    try {
        const res = await fetch(`${API_BASE}/list/status`);
        const data = await res.json();
        const container = document.getElementById('linkedList');
        if (!data.list || data.list.length === 0) {
            container.innerHTML = '<div class="list-node">NULL</div>';
        } else {
            container.innerHTML = data.list.map(v => `<div class="list-node">${v}</div>`).join('');
        }
    } catch (e) { console.error(e); }
}

async function refreshStack() {
    try {
        const res = await fetch(`${API_BASE}/stack/status`);
        const data = await res.json();
        const container = document.getElementById('stackContainer');
        if (!data.stack || data.stack.length === 0) {
            container.innerHTML = '<div>栈为空</div>';
        } else {
            container.innerHTML = [...data.stack].reverse().map(v => `<div class="stack-item">${v}</div>`).join('');
        }
    } catch (e) { console.error(e); }
}

async function refreshQueue() {
    try {
        const res = await fetch(`${API_BASE}/queue/status`);
        const data = await res.json();
        const container = document.getElementById('queueContainer');
        if (!data.queue || data.queue.length === 0) {
            container.innerHTML = '<div>队列为空</div>';
        } else {
            container.innerHTML = data.queue.map(v => `<div class="queue-item">${v}</div>`).join('');
        }
    } catch (e) { console.error(e); }
}

async function refreshTree() {
    try {
        const res = await fetch(`${API_BASE}/tree/status`);
        const data = await res.json();
        document.getElementById('inorderTraversal').innerText = data.inorder.length ? '[' + data.inorder.join(', ') + ']' : '空';
    } catch (e) { console.error(e); }
}

async function refreshHeap() {
    try {
        const res = await fetch(`${API_BASE}/heap/status`);
        const data = await res.json();
        const container = document.getElementById('heapContainer');
        if (!data.heap || data.heap.length === 0) {
            container.innerHTML = '<div>堆为空</div>';
        } else {
            container.innerHTML = data.heap.map(v => `<div class="heap-item">${v}</div>`).join('');
        }
    } catch (e) { console.error(e); }
}

async function refreshGraph() {
    try {
        const res = await fetch(`${API_BASE}/graph/status`);
        const data = await res.json();
        const container = document.getElementById('graphVisual');
        const graph = data.graph || {};
        const vertices = Object.keys(graph);
        document.getElementById('graphStats').innerText = `顶点数: ${vertices.length}`;
        if (vertices.length === 0) {
            container.innerHTML = '图为空';
        } else {
            let html = '<div style="font-family:monospace;font-size:13px">';
            for (let [v, neighbors] of Object.entries(graph)) {
                html += `<div>${v} → [${neighbors.join(', ')}]</div>`;
            }
            html += '</div>';
            container.innerHTML = html;
        }
    } catch (e) { console.error(e); }
}

// ==================== 排序和查找按钮 ====================
document.querySelectorAll('.sort-btn[data-sort]').forEach(btn => {
    btn.addEventListener('click', () => runSort(btn.dataset.sort));
});
document.querySelectorAll('.sort-btn[data-search]').forEach(btn => {
    btn.addEventListener('click', () => runSearch(btn.dataset.search));
});

async function runSort(type) {
    const input = document.getElementById('sortArrayInput').value;
    let arr = input.trim();
    if (arr.startsWith('[')) arr = arr.slice(1);
    if (arr.endsWith(']')) arr = arr.slice(0, -1);
    const numbers = arr.split(',').map(x => parseInt(x.trim())).filter(x => !isNaN(x));
    if (numbers.length === 0) {
        addMessage('请先输入数组', 'bot');
        return;
    }
    try {
        const res = await fetch(`${API_BASE}/sort/${type}`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ arr: numbers })
        });
        const data = await res.json();
        document.getElementById('sortResult').innerHTML = `<pre style="margin:0">${data.steps.join('\n')}</pre>`;
        addMessage(`📊 ${type}排序完成！`, 'bot');
    } catch (e) { console.error(e); }
}

async function runSearch(type) {
    const arrInput = document.getElementById('searchArrayInput').value;
    const target = parseInt(document.getElementById('searchTargetInput').value);
    if (isNaN(target)) {
        addMessage('请输入要查找的数字', 'bot');
        return;
    }
    let arr = arrInput.trim();
    if (arr.startsWith('[')) arr = arr.slice(1);
    if (arr.endsWith(']')) arr = arr.slice(0, -1);
    const numbers = arr.split(',').map(x => parseInt(x.trim())).filter(x => !isNaN(x));
    if (numbers.length === 0) {
        addMessage('请先输入数组', 'bot');
        return;
    }
    try {
        const res = await fetch(`${API_BASE}/search/${type}`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ arr: numbers, target: target })
        });
        const data = await res.json();
        document.getElementById('searchResult').innerHTML = `<pre style="margin:0">${data.steps.join('\n')}</pre>`;
        addMessage(`🔎 ${type}查找完成！`, 'bot');
    } catch (e) { console.error(e); }
}

// ==================== 发送消息 ====================
async function sendMessage() {
    const input = document.getElementById('chatInput');
    const userInput = input.value.trim();
    if (!userInput) return;

    addMessage(userInput, 'user');
    input.value = '';

    try {
        const res = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: userInput })
        });
        const data = await res.json();

        // 刷新当前模块（配置可能已改变）
        await refreshCurrentModule();

        addMessage(data.reply, 'bot');
    } catch (e) {
        addMessage('服务暂时不可用', 'bot');
    }
}

function addMessage(text, type) {
    const container = document.getElementById('chatMessages');
    const msg = document.createElement('div');
    msg.className = `message ${type === 'user' ? 'user-message' : 'bot-message'}`;
    msg.style.whiteSpace = 'pre-wrap';
    msg.innerHTML = text.replace(/\n/g, '<br>');
    container.appendChild(msg);
    container.scrollTop = container.scrollHeight;
}

// ==================== 初始化 ====================
refreshHash(); refreshList(); refreshStack(); refreshQueue();
refreshTree(); refreshHeap(); refreshGraph();

// 定时刷新哈希表配置和ASL
setInterval(() => {
    if (currentModule === 'hash') refreshHash();
    else if (currentModule === 'list') refreshList();
    else if (currentModule === 'stack') refreshStack();
    else if (currentModule === 'queue') refreshQueue();
    else if (currentModule === 'tree') refreshTree();
    else if (currentModule === 'heap') refreshHeap();
    else if (currentModule === 'graph') refreshGraph();
}, 2000);