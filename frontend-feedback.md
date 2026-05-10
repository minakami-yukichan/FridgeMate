# 前端代码改进反馈

> 范围：`frontend/src/` 下所有代码。合约不动。
> **注意：文中所有代码片段仅为思路参考，具体变量名、组件结构、样式写法等可根据实际代码自由调整，不必照抄。**

---

## 1. 对话页快捷引导选项

**问题：** `dialogue/index.vue:46-51` 中后端返回的建议问题（如「希望多久做完？」「几个人吃？」）被渲染为文字标签，点击后直接把问题文本原样发回 AI，AI 再解析语义——用户体验很绕。

**改进：** 前端维护一个快速回复映射表，识别建议问题中的关键词，弹出快捷选项按钮。思路参考：

```javascript
// 示意：对话页 script 中新增快捷回复映射表
const QUICK_REPLIES = {
  '多久': [
    { label: '15分钟内', text: '希望15分钟内做好' },
    { label: '30分钟', text: '30分钟内做好就行' },
    { label: '1小时', text: '1小时内做好' },
    { label: '无所谓', text: '时间无所谓' },
  ],
  '几个人': [
    { label: '一人食', text: '一个人吃' },
    { label: '两人', text: '两个人吃' },
    { label: '全家', text: '三四个人吃' },
  ],
  '菜系': [
    { label: '川菜', text: '想吃川菜' },
    { label: '粤菜', text: '想吃粤菜' },
    { label: '西餐', text: '想吃西餐' },
    { label: '随便', text: '不挑菜系' },
  ],
  '口味|清淡|辣': [
    { label: '清淡', text: '喜欢清淡口味' },
    { label: '辣', text: '偏辣一点' },
    { label: '酸甜', text: '喜欢酸甜口味' },
    { label: '都行', text: '口味不挑' },
  ],
};
```

模板部分思路：

```html
<!-- 示意：如果有快捷选项，渲染选项按钮；否则渲染原来的问题标签 -->
<view class="suggestions" v-if="msg.suggested_questions?.length">
  <template v-for="(q, sIdx) in msg.suggested_questions" :key="sIdx">
    <template v-if="getQuickReplies(q)">
      <text class="quick-label">{{ q }}</text>
      <view class="quick-options">
        <view class="quick-option-btn" v-for="rpl in getQuickReplies(q)" ...>
          {{ rpl.label }}
        </view>
      </view>
    </template>
    <view v-else class="suggestion-tag" @click="sendSuggested(q)">{{ q }}</view>
  </template>
</view>
```

**涉及文件：** `frontend/src/pages/dialogue/index.vue:46-55, 117-120`

---

## 2. 导航过度使用 `reLaunch`

**问题：** `index.vue:222-240` 中跳转历史、清单、助手、个人页面全部使用 `uni.reLaunch()`，会关闭所有已打开的页面再重建新页面。用户无法返回，且每次跳转页面都会闪白。

```javascript
const goToHistory = () => {
  uni.reLaunch({ url: '/pages/history/index' });  // 不推荐
};
```

**改进：** 底部 Tab 栏的页面之间切换用 `uni.navigateTo`，详情页或内部页用 `uni.navigateTo`。思路参考：

```javascript
// 示意：站内页面跳转，保留导航栈，使用 navigateTo 替代 reLaunch
const goToHistory = () => {
  uni.navigateTo({ url: '/pages/history/index' });
};
```

`pages.json` 中也可以为每个页面加 `"navigationBarAutoBackButton": true` 确保有返回按钮。

**涉及文件：** `frontend/src/pages/index/index.vue:225-240`、`dialogue/index.vue:169-183`（以及其他页面中类似的 reLaunch 调用）

---

## 3. 菜谱详情页对接库存匹配

**问题：** 菜谱详情页 `/pages/recipe/detail` 没有展示用户当前库存与菜谱所需食材的匹配情况。后端修复后（见后端反馈 #3），`RecipeDetail` 的 `missing_ingredients` 和 `match_rate` 会有真实数据，前端需要展示。

**改进：** 在详情页中接入匹配数据，展示：

```
你的冰箱匹配度: 67%
已有食材: 番茄、鸡蛋、盐
缺少食材: 葱花、白糖
```

具体实现（取决于当前 `recipe/detail` 页面的实现方式）：

1. 从 API 返回中读取 `match_rate` 和 `missing_ingredients`
2. 渲染匹配度进度条（绿色 = 已有 / 红色 = 缺少）
3. 对缺失食材提供「加入购物清单」按钮（已有功能，确保能正常工作）

**涉及文件：** `frontend/src/pages/recipe/detail.vue`

---

## 4. 默认图片本地化

**问题：** `RecipeCard.vue:44` 和 `index.vue:246` 硬编码了 Unsplash 外链作为默认菜谱图片。离线环境或弱网络时图片加载失败显示空白。

```javascript
const defaultImg = 'https://images.unsplash.com/photo-1498837167339-4705a201c107?q=80&w=500&auto=format&fit=crop';
```

**改进：** 准备一张本地默认菜谱占位图，放在 `frontend/src/static/default-recipe.png`，将硬编码的外链替换为本地引用。可以用简单的食物 icon 或纯色背景占位。

**涉及文件：** `frontend/src/components/RecipeCard.vue:44`、`frontend/src/pages/index/index.vue:246`、`frontend/src/pages/dialogue/index.vue:107`

---

## 5. 购物清单 checked 后一键入库

**问题：** 当前购物清单页 `shopping/index.vue` 中，勾选物品只是标记 `checked=true`。用户买完菜后，想把这批食材加进库存，需要切到库存页手动逐条录入，体验割裂。

**改进：** 在购物清单页加一个「已购买，一键入库」按钮。思路参考：

```javascript
// 示意：遍历已勾选项，逐条调 API 入库
const batchAddToInventory = async () => {
  const checkedItems = shoppingList.value.filter(i => i.checked);
  if (!checkedItems.length) return;
  for (const item of checkedItems) {
    await http.post('/api/inventory/add', {
      ingredient_name: item.ingredient_name,
      ingredient_category: '其他',
      quantity: item.quantity,
      unit: item.unit,
    });
    await http.delete(`/api/shopping-list/${item.item_id}`);
  }
  // 刷新列表
};
```

**涉及文件：** `frontend/src/pages/shopping/index.vue`

---

## 6. 助手欢迎语丰富化

**问题：** `dialogue/index.vue:110-114` 初始欢迎语只有一句，建议问题也只有 3 个通用选项：

```javascript
content: '你好呀！我是您的 AI 厨房助手。告诉我你想吃什么……',
suggested_questions: ['推荐快手菜', '来点开胃菜', '适合两人的美食']
```

**改进：** 扩展欢迎语，增加按场景/菜系分类的快捷入口。内容自行调整，参考方向如下：

```javascript
// 示意：丰富后的欢迎语，内容可自行调整
const messages = ref([
  {
    role: 'assistant',
    content: '你好！我是你的 AI 厨房助手……',
    suggested_questions: [
      '推荐快手菜',
      '适合减脂的菜',
      '适合两人的晚餐',
      '川菜有什么推荐',
      '清淡的家常菜',
      '适合宴客的大菜',
    ],
  },
]);
```

**涉及文件：** `frontend/src/pages/dialogue/index.vue:109-115`

---

## 7. 错误提示优化

**问题：** `request.js:28-33` 中业务错误只有 toast 一闪而过，用户可能没注意到。在关键页面缺少内联错误提示：

```javascript
if (res.code !== 0) {
  uni.showToast({ title: res.message || '请求失败', icon: 'none' });
  return Promise.reject(new Error(res.message || 'Error'));
}
```

**改进：**
1. 登录页面：用户名或密码错误时，在表单下方显示红色内联错误文字，而非 toast
2. 对话页面：LLM 返回 5000 时，确保聊天界面显示友好兜底消息
3. 库存添加页面：食材名为空或数量无效时，在输入框下方就地提示

更具体的做法：在请求拦截器中，除 4010 保留 toast + 跳转外，其余业务错误码仅 reject，由各页面自行 catch 并展示内联错误。

思路参考：

```javascript
// 示意：登录页内联错误提示
try {
  await http.post('/api/user/login', { username, password });
} catch (err) {
  loginError.value = err.message || '登录失败';
}
```

在拦截器中，4010 保留 toast + 跳转，其余错误码改为仅 reject，由各页面自行展示。

**涉及文件：** `frontend/src/utils/request.js:24-43`、`frontend/src/pages/login/login.vue`、`frontend/src/pages/dialogue/index.vue`

---

## 8. 为每道菜配置图片

**问题：** 当前种子菜谱的 `image_url` 全部为空 (`null`)，所有页面都回退到一张默认 Unsplash 外链占位图，导致菜谱列表、推荐卡片、详情页看起来千篇一律，视觉效果差。

**改进：** 为种子菜谱中的每道菜找一张对应的食物图片。方式二选一：

**方案 A（推荐，简单快速）：** 从 Unsplash 或 Pexels 等免费图库为每道菜找一张图片 URL，直接更新 `backend/app/seed_data/recipes.json` 中的 `image_url` 字段。比如：

```json
{
  "recipe_name": "番茄炒蛋",
  "image_url": "https://images.unsplash.com/photo-xxx?w=400",
  ...
}
```

**方案 B（纯前端）：** 在 `frontend/src/utils/` 下新建 `recipe-images.js`，维护一个菜名到图片 URL 的映射表，在各页面的 `defaultImg` 逻辑中先查映射表再降级到默认图。好处是不用改后端数据。

无论哪种方案，确保每道菜都有一张不同的图片。可以参考以下来源：
- Unsplash: `https://unsplash.com/` 搜索中文菜名对应的英文（如 `tomato egg stir fry`）
- 也可以在 `frontend/src/static/` 下放一组本地占位图按菜系分类

**涉及文件（方案 A）：** `backend/app/seed_data/recipes.json`
**涉及文件（方案 B）：** 新建 `frontend/src/utils/recipe-images.js`，修改 `RecipeCard.vue`、`index.vue`、`dialogue/index.vue` 中的默认图逻辑

---

## 9. 首页「只用现有食材做菜」快捷入口

**问题：** 根据产品方案，首页应提供「只用现有食材做菜」的快捷入口，让用户一键查看不差任何食材就能做的菜谱。后端 API `POST /api/recommend/by-inventory` 已支持 `only_in_stock: true` 参数（`recommend.py:94`），但前端首页没有对应的入口按钮。

**改进：** 在首页 `index.vue` 的操作区增加一个快捷入口按钮。点击后可以直接调推荐接口（`only_in_stock: true`），跳到推荐页并传入参数；或在首页下方单独展示「不差食材就可以做的菜」卡片区。

思路参考：

```javascript
// 示意：首页新增快捷入口
const goToInStockRecipes = async () => {
  // 方式一：调到推荐页，通过 query 传参
  uni.navigateTo({ url: '/pages/recipe/search?only_in_stock=1' });

  // 方式二：直接在首页弹出结果
  // const res = await http.post('/api/recommend/by-inventory', { only_in_stock: true });
  // ...
};
```

页面中加一个醒目按钮即可，如「冰箱里就能做」或者「不差食材 ✅」，放在欢迎头部下方或 dashboard 卡片旁边。

**涉及文件：** `frontend/src/pages/index/index.vue`

---

| 优先级 | 项目 |
|---|---|
| **必须做** | #1 快捷引导选项 solved、#3 菜谱详情匹配 solved、#6 欢迎语丰富 solved、#8 菜谱图片 solved、#9 首页快捷入口 solved |
| **建议做** | #2 reLaunch 改 navigateTo solved、#5 购物清单一键入库 solved |
| **顺手改** | #4 默认图片本地化 solved、#7 错误提示优化 solved |
