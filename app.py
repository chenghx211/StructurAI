from flask import Flask, request, jsonify
from flask_cors import CORS
import heapq
from collections import deque
import re
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# ==================== DeepSeek API 配置（可选） ====================
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
deepseek_client = None
if DEEPSEEK_API_KEY:
    try:
        from openai import OpenAI

        deepseek_client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")
        print("✅ DeepSeek API 已配置")
    except:
        pass

# ==================== 全局状态 ====================
current_module = "hash"

# ==================== 哈希表模块（可配置版 + ASL统计） ====================
hash_config = {"divisor": 7, "size": 10, "probe": "quadratic"}
hash_table = [None] * hash_config["size"]

# ASL 统计
asl_stats = {
    "total_probes": 0,  # 总探测次数
    "successful_searches": 0,  # 成功查找次数
    "insert_probes": 0,  # 插入时的总探测次数
    "insert_count": 0  # 插入次数
}


def reset_asl_stats():
    """重置 ASL 统计"""
    global asl_stats
    asl_stats = {
        "total_probes": 0,
        "successful_searches": 0,
        "insert_probes": 0,
        "insert_count": 0
    }


def hash_func(key):
    return key % hash_config["divisor"]


def linear_probe(start, step, size):
    return (start + step) % size


def quadratic_probe(start, step, size):
    return (start + step * step) % size


def get_probe_func():
    return quadratic_probe if hash_config["probe"] == "quadratic" else linear_probe


def get_probe_name():
    return "平方探测" if hash_config["probe"] == "quadratic" else "线性探测"


def hash_insert(key):
    global asl_stats
    H = hash_func(key)
    start = H % hash_config["size"]
    steps = [f"📌 插入 {key}", f"① H = {key} % {hash_config['divisor']} = {H}",
             f"② 起始索引 = {H} % {hash_config['size']} = {start}",
             f"③ 冲突策略: {get_probe_name()}"]

    idx = start
    step = 0
    probe_count = 1  # 第一次探测计数
    probe_func = get_probe_func()

    while hash_table[idx] is not None and hash_table[idx] != key:
        if step == 0:
            steps.append(f"⚠️ 冲突！索引 {start} 已被 {hash_table[start]} 占用")
        step += 1
        probe_count += 1
        idx = probe_func(H, step, hash_config["size"])
        if hash_config["probe"] == "linear":
            steps.append(f"   线性探测 {step}: ({H} + {step}) % {hash_config['size']} = {idx}")
        else:
            steps.append(f"   平方探测 {step}: ({H} + {step}²) % {hash_config['size']} = {idx}")
        if step >= hash_config["size"]:
            steps.append("❌ 表已满")
            return {"success": False, "steps": steps}

    if hash_table[idx] == key:
        steps.append(f"⚠️ {key} 已存在")
        return {"success": False, "steps": steps}

    hash_table[idx] = key
    steps.append(f"✅ 插入成功！位置 {idx}，探测次数: {probe_count}")

    # 更新 ASL 统计
    asl_stats["insert_probes"] += probe_count
    asl_stats["insert_count"] += 1

    return {"success": True, "steps": steps, "probes": probe_count}


def hash_search(key):
    global asl_stats
    H = hash_func(key)
    start = H % hash_config["size"]
    steps = [f"🔎 查找 {key}", f"① H = {key} % {hash_config['divisor']} = {H}",
             f"② 起始索引 = {H} % {hash_config['size']} = {start}"]

    idx = start
    step = 0
    probes = 1
    probe_func = get_probe_func()

    while hash_table[idx] is not None:
        if hash_table[idx] == key:
            steps.append(f"✨ 找到！索引 {idx}，探测次数: {probes}")
            # 更新 ASL 统计
            asl_stats["total_probes"] += probes
            asl_stats["successful_searches"] += 1
            return {"success": True, "steps": steps, "probes": probes}
        step += 1
        probes += 1
        idx = probe_func(H, step, hash_config["size"])
        steps.append(f"   探测 {step}: 索引 {idx}")
        if step >= hash_config["size"]:
            break
    steps.append(f"❌ 未找到 {key}")
    return {"success": False, "steps": steps, "probes": probes}


def hash_reset():
    global hash_table
    hash_table = [None] * hash_config["size"]
    reset_asl_stats()
    return {"success": True, "steps": ["🗑️ 哈希表已重置，ASL统计已清零"]}


def hash_update_config(divisor=None, size=None, probe=None):
    global hash_table, hash_config
    if divisor is not None and divisor > 0:
        hash_config["divisor"] = divisor
    if size is not None and size > 0:
        hash_config["size"] = size
        hash_table = [None] * size
        reset_asl_stats()  # 表长改变，重置 ASL
    if probe is not None and probe in ["linear", "quadratic"]:
        hash_config["probe"] = probe
    return hash_config


def get_asl():
    """计算平均查找长度"""
    # 成功查找的平均查找长度
    if asl_stats["successful_searches"] > 0:
        asl_success = asl_stats["total_probes"] / asl_stats["successful_searches"]
    else:
        asl_success = 0

    # 插入的平均探测次数
    if asl_stats["insert_count"] > 0:
        asl_insert = asl_stats["insert_probes"] / asl_stats["insert_count"]
    else:
        asl_insert = 0

    return {
        "asl_success": round(asl_success, 3),
        "asl_insert": round(asl_insert, 3),
        "total_searches": asl_stats["successful_searches"],
        "total_inserts": asl_stats["insert_count"],
        "total_probes": asl_stats["total_probes"],
        "insert_probes": asl_stats["insert_probes"]
    }


def hash_status():
    filled = sum(1 for v in hash_table if v is not None)
    asl = get_asl()
    return {
        "table": hash_table,
        "config": hash_config.copy(),
        "stats": {
            "filled": filled,
            "load_factor": round(filled / hash_config["size"], 3),
            "asl_success": asl["asl_success"],
            "asl_insert": asl["asl_insert"],
            "total_searches": asl["total_searches"],
            "total_inserts": asl["total_inserts"]
        }
    }


# ==================== 其他模块（保持原样） ====================
class ListNode:
    def __init__(self, val):
        self.val = val
        self.next = None


linked_list_head = None


def linked_list_to_list():
    result, curr = [], linked_list_head
    while curr:
        result.append(curr.val)
        curr = curr.next
    return result


def linked_list_insert(val):
    global linked_list_head
    steps = [f"📌 链表插入 {val}"]
    new_node = ListNode(val)
    if linked_list_head is None:
        linked_list_head = new_node
        steps.append(f"链表为空，{val} 作为头结点")
    else:
        curr = linked_list_head
        while curr.next:
            curr = curr.next
        curr.next = new_node
        steps.append(f"插入到尾结点")
    steps.append(f"当前链表: {linked_list_to_list()}")
    return {"success": True, "steps": steps}


def linked_list_reset():
    global linked_list_head
    linked_list_head = None
    return {"success": True, "steps": ["🔗 链表已重置"]}


def linked_list_status():
    return {"list": linked_list_to_list()}


# 栈
stack = []


def stack_push(val):
    stack.append(val)
    return {"success": True, "steps": [f"📥 入栈 {val}", f"栈: {stack}"]}


def stack_pop():
    if not stack:
        return {"success": False, "steps": ["❌ 栈为空"]}
    val = stack.pop()
    return {"success": True, "steps": [f"📤 出栈 {val}", f"栈: {stack}"]}


def stack_reset():
    global stack
    stack = []
    return {"success": True, "steps": ["📚 栈已重置"]}


def stack_status():
    return {"stack": stack}


# 队列
queue = []


def queue_enqueue(val):
    queue.append(val)
    return {"success": True, "steps": [f"📥 入队 {val}", f"队列: {queue}"]}


def queue_dequeue():
    if not queue:
        return {"success": False, "steps": ["❌ 队列为空"]}
    val = queue.pop(0)
    return {"success": True, "steps": [f"📤 出队 {val}", f"队列: {queue}"]}


def queue_reset():
    global queue
    queue = []
    return {"success": True, "steps": ["📋 队列已重置"]}


def queue_status():
    return {"queue": queue}


# 二叉树
class TreeNode:
    def __init__(self, val):
        self.val = val
        self.left = None
        self.right = None


tree_root = None


def tree_insert(root, val, steps):
    if root is None:
        steps.append(f"✅ 插入 {val}")
        return TreeNode(val)
    if val < root.val:
        steps.append(f"{val} < {root.val}，向左")
        root.left = tree_insert(root.left, val, steps)
    elif val > root.val:
        steps.append(f"{val} > {root.val}，向右")
        root.right = tree_insert(root.right, val, steps)
    else:
        steps.append(f"⚠️ {val} 已存在")
    return root


def bst_insert(val):
    global tree_root
    steps = [f"🌳 二叉搜索树插入 {val}"]
    tree_root = tree_insert(tree_root, val, steps)
    return {"success": True, "steps": steps}


def tree_reset():
    global tree_root
    tree_root = None
    return {"success": True, "steps": ["🌳 二叉树已重置"]}


def tree_status():
    result = []

    def inorder(r):
        if r:
            inorder(r.left)
            result.append(r.val)
            inorder(r.right)

    inorder(tree_root)
    return {"inorder": result}


# 堆
heap = []


def heap_insert(val):
    heapq.heappush(heap, val)
    return {"success": True, "steps": [f"📌 最小堆插入 {val}", f"堆: {heap}"]}


def heap_extract():
    if not heap:
        return {"success": False, "steps": ["❌ 堆为空"]}
    val = heapq.heappop(heap)
    return {"success": True, "steps": [f"📤 取出最小值 {val}", f"堆: {heap}"]}


def heap_reset():
    global heap
    heap = []
    return {"success": True, "steps": ["🗃️ 堆已重置"]}


def heap_status():
    return {"heap": heap}


# 图
graph = {}


def graph_add_vertex(v):
    if v not in graph:
        graph[v] = []
        return {"success": True, "steps": [f"📌 添加顶点 {v}"]}
    return {"success": False, "steps": [f"顶点 {v} 已存在"]}


def graph_add_edge(u, v):
    steps = []
    if u not in graph:
        graph[u] = []
        steps.append(f"自动创建顶点 {u}")
    if v not in graph:
        graph[v] = []
        steps.append(f"自动创建顶点 {v}")
    graph[u].append(v)
    graph[v].append(u)
    steps.append(f"添加边 {u} ↔ {v}")
    return {"success": True, "steps": steps}


def graph_reset():
    global graph
    graph = {}
    return {"success": True, "steps": ["📊 图已重置"]}


def graph_status():
    return {"graph": graph}


# 排序
def quick_sort_algo(arr):
    if not arr:
        return {"steps": ["请提供数组"]}
    steps = [f"📊 快速排序: {arr}"]
    arr = arr.copy()

    def quick(arr, low, high):
        if low < high:
            pi = partition(arr, low, high)
            steps.append(f"枢轴 {arr[pi]} 放到位置 {pi}: {arr}")
            quick(arr, low, pi - 1)
            quick(arr, pi + 1, high)

    def partition(arr, low, high):
        pivot = arr[high]
        i = low - 1
        for j in range(low, high):
            if arr[j] <= pivot:
                i += 1
                arr[i], arr[j] = arr[j], arr[i]
        arr[i + 1], arr[high] = arr[high], arr[i + 1]
        return i + 1

    quick(arr, 0, len(arr) - 1)
    steps.append(f"✅ 排序完成: {arr}")
    return {"steps": steps}


def bubble_sort_algo(arr):
    if not arr:
        return {"steps": ["请提供数组"]}
    steps = [f"📊 冒泡排序: {arr}"]
    arr = arr.copy()
    n = len(arr)
    for i in range(n):
        swapped = False
        for j in range(n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swapped = True
                steps.append(f"交换 → {arr}")
        if not swapped:
            break
    steps.append(f"✅ 排序完成: {arr}")
    return {"steps": steps}


# 查找
def linear_search(arr, target):
    steps = [f"🔎 线性查找 {target}"]
    for i, v in enumerate(arr):
        steps.append(f"检查索引 {i}: {v}")
        if v == target:
            steps.append(f"✨ 找到！索引 {i}")
            return {"success": True, "steps": steps}
    steps.append(f"❌ 未找到")
    return {"success": False, "steps": steps}


def binary_search(arr, target):
    steps = [f"🔎 二分查找 {target}"]
    arr = sorted(arr)
    steps.append(f"排序后: {arr}")
    left, right = 0, len(arr) - 1
    while left <= right:
        mid = (left + right) // 2
        steps.append(f"中间位置 {mid}: {arr[mid]}")
        if arr[mid] == target:
            steps.append(f"✨ 找到！索引 {mid}")
            return {"success": True, "steps": steps}
        elif arr[mid] < target:
            steps.append(f"{target} > {arr[mid]}，向右")
            left = mid + 1
        else:
            steps.append(f"{target} < {arr[mid]}，向左")
            right = mid - 1
    steps.append(f"❌ 未找到")
    return {"success": False, "steps": steps}


# ==================== 简单命令快速处理 ====================
def quick_match(user_input):
    global current_module
    lower = user_input.lower()

    # 插入数字
    insert_match = re.search(r'插入\s*(\d+)', user_input)
    if insert_match:
        num = int(insert_match.group(1))
        if current_module == "hash":
            result = hash_insert(num)
            return "\n".join(result["steps"])
        elif current_module == "list":
            return "\n".join(linked_list_insert(num)["steps"])
        elif current_module == "stack":
            return "\n".join(stack_push(num)["steps"])
        elif current_module == "queue":
            return "\n".join(queue_enqueue(num)["steps"])
        elif current_module == "tree":
            return "\n".join(bst_insert(num)["steps"])
        elif current_module == "heap":
            return "\n".join(heap_insert(num)["steps"])

    # 查找
    search_match = re.search(r'查找\s*(\d+)', user_input)
    if search_match and current_module == "hash":
        return "\n".join(hash_search(int(search_match.group(1)))["steps"])

    # 重置
    if "重置" in user_input:
        if current_module == "hash":
            return "\n".join(hash_reset()["steps"])
        elif current_module == "list":
            return "\n".join(linked_list_reset()["steps"])
        elif current_module == "stack":
            return "\n".join(stack_reset()["steps"])
        elif current_module == "queue":
            return "\n".join(queue_reset()["steps"])
        elif current_module == "tree":
            return "\n".join(tree_reset()["steps"])
        elif current_module == "heap":
            return "\n".join(heap_reset()["steps"])

    # ASL 查询
    if "平均查找长度" in user_input or "ASL" in user_input.upper() or "查找长度" in user_input:
        if current_module == "hash":
            status = hash_status()
            asl = status["stats"]
            return f"""📊 哈希表性能统计：

🔍 成功查找平均长度 (ASL_succ) = {asl['asl_success']}
📝 插入平均探测次数 (ASL_insert) = {asl['asl_insert']}

📈 统计信息：
• 成功查找次数: {asl['total_searches']}
• 插入次数: {asl['total_inserts']}
• 总探测次数: {asl['total_probes']}
• 当前装载因子: {asl['load_factor']}

💡 提示：ASL 越小，哈希表性能越好。"""

    # 模块切换
    if "切换到" in user_input:
        if "哈希表" in user_input:
            current_module = "hash"
            return "✅ 已切换到哈希表模块"
        elif "链表" in user_input:
            current_module = "list"
            return "✅ 已切换到链表模块"
        elif "栈" in user_input:
            current_module = "stack"
            return "✅ 已切换到栈模块"
        elif "队列" in user_input:
            current_module = "queue"
            return "✅ 已切换到队列模块"
        elif "二叉树" in user_input or "树" in user_input:
            current_module = "tree"
            return "✅ 已切换到二叉树模块"
        elif "堆" in user_input:
            current_module = "heap"
            return "✅ 已切换到堆模块"
        elif "图" in user_input:
            current_module = "graph"
            return "✅ 已切换到图模块"
        elif "排序" in user_input:
            current_module = "sort"
            return "✅ 已切换到排序模块"

    return None


# ==================== 本地处理复合命令 ====================
def process_complex_command(user_input):
    """本地解析复合命令，不依赖 AI"""
    global current_module

    if current_module != "hash":
        return None

    results = []

    # 提取所有数字
    nums = re.findall(r'(\d+)', user_input)
    num_index = 0

    # 处理哈希函数修改
    if "哈希函数" in user_input and ("改为" in user_input or "改成" in user_input):
        if num_index < len(nums):
            new_divisor = int(nums[num_index])
            num_index += 1
            hash_update_config(divisor=new_divisor)
            results.append(f"✅ 哈希函数已改为 key % {new_divisor}")

    # 处理表长修改
    if "表长" in user_input and ("改为" in user_input or "改成" in user_input):
        if num_index < len(nums):
            new_size = int(nums[num_index])
            num_index += 1
            if 3 <= new_size <= 30:
                hash_update_config(size=new_size)
                results.append(f"✅ 表长已改为 {new_size}，哈希表已重置")
            else:
                results.append(f"⚠️ 表长 {new_size} 超出范围(3-30)")

    # 处理探测方式
    if "线性探测" in user_input:
        hash_update_config(probe="linear")
        results.append("✅ 冲突策略已改为线性探测 (H + i) % 表长")
    elif "平方探测" in user_input:
        hash_update_config(probe="quadratic")
        results.append("✅ 冲突策略已改为平方探测 (H + i²) % 表长")

    if results:
        return "\n\n".join(results)

    return None


# ==================== API 路由 ====================
@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json
    user_message = data.get('message', '')

    print(f"\n📨 收到: {user_message}")

    # 1. 先用快速匹配处理简单命令
    quick_result = quick_match(user_message)
    if quick_result:
        print(f"✅ 快速匹配成功")
        return jsonify({"reply": quick_result, "type": "result"})

    # 2. 尝试本地解析复合命令
    complex_result = process_complex_command(user_message)
    if complex_result:
        print(f"✅ 复合命令解析成功")
        return jsonify({"reply": complex_result, "type": "result"})

    # 3. 如果都不匹配，返回帮助
    return jsonify({"reply": """📖 支持的命令:

🔍 **哈希表模块**
• 插入 数字
• 查找 数字
• 重置
• 平均查找长度 / ASL
• 哈希函数改为 key % 13，表长改为 7，线性探测
• 修改哈希函数为 key % 13
• 表长改为 7
• 线性探测 / 平方探测

🔄 **模块切换**
• 切换到链表 / 切换到栈 / 切换到队列
• 切换到二叉树 / 切换到堆 / 切换到图
• 切换到排序 / 切换到查找

💡 提示：输入"平均查找长度"可以查看 ASL 性能统计""", "type": "text"})


# ==================== 状态API ====================
@app.route('/api/hash/status', methods=['GET'])
def api_hash_status():
    return jsonify(hash_status())


@app.route('/api/list/status', methods=['GET'])
def api_list_status():
    return jsonify(linked_list_status())


@app.route('/api/stack/status', methods=['GET'])
def api_stack_status():
    return jsonify(stack_status())


@app.route('/api/queue/status', methods=['GET'])
def api_queue_status():
    return jsonify(queue_status())


@app.route('/api/tree/status', methods=['GET'])
def api_tree_status():
    return jsonify(tree_status())


@app.route('/api/heap/status', methods=['GET'])
def api_heap_status():
    return jsonify(heap_status())


@app.route('/api/graph/status', methods=['GET'])
def api_graph_status():
    return jsonify(graph_status())


@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})


@app.route('/')
def index():
    return app.send_static_file('index.html')


if __name__ == '__main__':
    print("=" * 60)
    print("🚀 StructurAI - 数据结构课程教学智能体")
    print("=" * 60)
    print(f"📐 当前哈希表配置:")
    print(f"   哈希函数: key % {hash_config['divisor']}")
    print(f"   表长: {hash_config['size']}")
    print(f"   冲突策略: {'平方探测' if hash_config['probe'] == 'quadratic' else '线性探测'}")
    print("=" * 60)
    print("✅ 新增 ASL（平均查找长度）统计功能")
    print("   输入 '平均查找长度' 查看性能统计")
    print("=" * 60)
    print("🌐 访问地址: http://localhost:5000")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=True)