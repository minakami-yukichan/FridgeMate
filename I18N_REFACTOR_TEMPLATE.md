# i18n 改造模板指南

已完成国际化的页面（✅）：
- profile.vue
- login.vue
- dialogue.vue

剩余 9 个页面的快速改造方案

---

## 改造步骤（通用模板）

每个页面需要做以下几步：

### Step 1: Script 顶部添加 i18n

```javascript
import { useI18n } from 'vue-i18n';
import { onShow } from '@dcloudio/uni-app';

const { t } = useI18n();

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.pageName') });
});
```

### Step 2: 替换规则

- **Template 中**：`文本` → `{{ $t('key.text') }}`  
- **Template 中**：`:placeholder="文本"` → `:placeholder="$t('key.text')"`
- **Script 中数组**：改为 `computed(() => t('key.array'))` 获取
- **Script 中字符串**：`'文本'` → `t('key.text')`
- **showModal/showToast**：`title: '文本'` → `title: t('key.text')`
- **Bottom Tab Bar**：统一用 `{{ $t('common.tab.xxx') }}`

---

## 各页面改造清单

### 1️⃣ history/index.vue

**关键中文文本位置**：
- L4: `正在加载您的美食回忆录...` → `$t('history.loadingTitle')`
- L10: `还没有记录过哦，快去做一道菜吧~` → `$t('history.emptyState')`  
- L45-51: 各种 showModal title/content 和 toast
- L71-79: Tab Bar labels

**数组改造**：无

**showModal 改造示例**：
```javascript
uni.showModal({
  title: t('history.notesModalTitle.add'),  // 或 .edit
  content: '',
  editable: true,
  placeholderText: t('history.notesPlaceholder'),
  success: (res) => {
    if (res.confirm && res.content) {
      // ...
      uni.showToast({ title: t('history.toastSaved'), icon: 'success' });
    }
  }
});
```

---

### 2️⃣ index/index.vue

**关键中文文本位置**：
- L6: `正在加载为您准备的美味...` → `$t('index.loadingTitle')`
- L13: `今天想吃点什么呢？` → `$t('index.welcomeText')`
- L18-24: 仪表板卡片标签
- L29-30: 快捷入口标题和副标题
- L54-61: 各区块标题
- L118-135: 私房菜卡片内容和动作按钮

**数组改造**：无

**动态标签示例**：
```html
<text>{{ $t('index.dashboardAllIngredients') }}</text>
<text>{{ $t('index.sectionExpiringText') }}</text>
<text>{{ $t('index.missingIngredients') }}</text>
```

---

### 3️⃣ shopping/index.vue

**关键中文文本位置**：
- L2-5: Input placeholder 和标签
- L11: `清单里空空如也，快去加点吧~` → `$t('shopping.empty')`
- L28-35: Tab Bar labels
- L65-90: 各种 showModal 和 showToast

**数组改造**（重点）：
```javascript
const CATEGORIES = computed(() => t('shopping.categories'));
```

**批量操作按钮示例**：
```html
<text>{{ $t('shopping.batchActionSelected', { count: checkedCount }) }}</text>
<button v-if="checkedCount > 0">
  {{ $t('shopping.btnBatchAdd') }}
</button>
```

---

### 4️⃣ inventory/add.vue & inventory/list.vue

**add.vue 关键位置**：
- 所有 label 和 placeholder
- CATEGORIES 数组 → `computed(() => t('inventory.add.categories'))`
- 所有验证错误提示
- showToast 消息

**list.vue 关键位置**：
- L5: placeholder → `$t('inventory.list.placeholder')`
- L12-15: Tab 筛选标签 → `$t('inventory.list.tabXxx')`
- L20: 空状态 → `$t('inventory.list.empty')`
- L55-70: showModal 和 showToast

---

### 5️⃣ recipe/detail.vue & recipe/search.vue

**detail.vue 关键位置**：
- L3: `正在精心为您准备菜谱详情...` → `$t('recipe.detail.loadingTitle')`
- L25-30: 匹配度、食材列表标题
- L45-50: 操作按钮
- showModal 中文本

**search.vue 关键位置**：
- L2: placeholder
- L10: `冰箱里就能做` → `$t('recipe.search.inStockTitle')`
- L15: 空状态

---

### 6️⃣ private-recipe/add.vue、list.vue、detail.vue

**add.vue 改造**：
- 所有 label、placeholder
- difficulties 数组 → `computed(() => t('privateRecipe.add.difficulties'))`
- 所有验证和 showToast

**list.vue 改造**：
- placeholder
- 空状态

**detail.vue 改造**：
- 匹配度、食材、步骤标题
- `编辑`、`删除`、`添加到购物清单`按钮
- showModal 中文本

---

## 快速验证清单

改造每个页面后，检查：
- [ ] 页面加载时能正确显示中文/英文
- [ ] 点击 profile 页面的语言切换，该页面也即时切换
- [ ] showModal/showToast 的标题和内容已翻译
- [ ] Tab Bar 标签已翻译
- [ ] 所有 placeholder 已翻译
- [ ] 如有数组（如分类），通过 computed 从 i18n 获取

---

## 实现建议

### 高效完成方案（推荐）

由于剩余 9 个页面，建议用以下步骤：

1. **一次完成所有 template 替换**  
   - 逐个页面改完所有 `{{ 文本 }}` → `{{ $t('key') }}`
   - 使用编辑器的查找替换功能加速

2. **批量改 script**  
   - 每个页面顶部加上 `useI18n()` 和 `onShow()`
   - 所有 showModal/showToast 的文本替换为 `t('key')`

3. **处理数组**  
   - shopping/categories
   - inventory/categories  
   - privateRecipe/difficulties
   - 全部改为 `computed(() => t('key'))`

4. **测试**  
   - 进入 profile，切换语言
   - 检查各页面是否即时变更

---

## 常见错误

❌ **错误**：在 computed/watch 中忘记 `.value`  
✅ **正确**：`QUICK_REPLY_MAP.value`

❌ **错误**：hardcode 数组而不是从 i18n 获取  
✅ **正确**：`const categories = computed(() => t('shopping.categories'))`

❌ **错误**：忘记在 onShow 中设置 navigationBarTitle  
✅ **正确**：每个页面的 onShow 都要有 `uni.setNavigationBarTitle({ title: t('nav.pageName') })`

❌ **错误**：showToast 中直接写中文  
✅ **正确**：`uni.showToast({ title: t('shopping.errorName') })`

---

## 参考完整实现

见 3 个已完成的页面：
- `src/pages/profile/profile.vue` ✅ 完整 i18n 示例
- `src/pages/login/login.vue` ✅ 表单验证 i18n 示例
- `src/pages/dialogue/index.vue` ✅ 数组和复杂文本 i18n 示例

复制这些页面的模式到其他页面即可。
