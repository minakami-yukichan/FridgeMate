/**
 * i18n 自动转换脚本（辅助工具）
 *
 * 使用方式：
 * 1. 在 VSCode 中打开需要转换的 .vue 文件
 * 2. 使用查找替换（Ctrl+H）执行下列正则替换
 * 3. 根据页面特性手动调整 key 名称
 */

// ===== TEMPLATE 部分替换规则 =====

// 规则 1: 替换简单中文标签
// 正则: >([^<{]+)<
// 示例: >首页< 替换为 >{{ $t('common.tab.home') }}<
// 需要手动设定 key 值

// 规则 2: 替换 placeholder
// 查找: placeholder="([^"]+)"
// 替换: :placeholder="$t('MODULE.key')"
// 示例: placeholder="搜索食材..." → :placeholder="$t('inventory.list.placeholder')"

// 规则 3: 替换 showToast 标题
// 查找: title: '([^']+)'
// 替换: title: t('MODULE.key')
// 示例: title: '删除成功' → title: t('history.toastDeleted')

// 规则 4: 替换 showModal 标题和内容
// 查找: title: '([^']+)',
// 替换: title: t('MODULE.title'),
// 查找: content: '([^']+)',
// 替换: content: t('MODULE.content'),

// ===== SCRIPT 部分替换规则 =====

// 规则 5: 在 script setup 顶部添加
/*
import { useI18n } from 'vue-i18n';
import { onShow } from '@dcloudio/uni-app';

const { t } = useI18n();

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.pageName') });
});
*/

// 规则 6: 错误提示和验证消息
// 查找: errorMsg.value = '([^']+)';
// 替换: errorMsg.value = t('MODULE.key');

// 规则 7: showToast 整行替换
// 查找: uni.showToast\({ title: '([^']+)', icon: 'success' \}\);
// 替换: uni.showToast({ title: t('MODULE.toastKey'), icon: 'success' });

// ===== 关键页面的数组替换 =====

// shopping/index.vue
// 查找: const CATEGORIES = \['[^]]+'\];
// 替换:
/*
const CATEGORIES = computed(() => t('shopping.categories'));
*/

// inventory/add.vue
// 查找: const CATEGORIES = \['[^]]+'\];
// 替换:
/*
const CATEGORIES = computed(() => t('inventory.add.categories'));
*/

// ===== Tab Bar 统一替换 =====

// 所有页面的 Bottom Tab Bar
// 查找: <text class="label">首页</text>
// 替换: <text class="label">{{ $t('common.tab.home') }}</text>

// 对应的 Tab labels:
/*
$t('common.tab.home')        // 首页
$t('common.tab.history')     // 历史
$t('common.tab.assistant')   // 助手
$t('common.tab.shopping')    // 清单
$t('common.tab.profile')     // 个人
*/

// ===== 快速检查清单 =====

const PAGES_TO_CONVERT = [
  {
    path: 'src/pages/history/index.vue',
    module: 'history',
    navKey: 'nav.history'
  },
  {
    path: 'src/pages/index/index.vue',
    module: 'index',
    navKey: 'nav.home'
  },
  {
    path: 'src/pages/shopping/index.vue',
    module: 'shopping',
    navKey: 'nav.shopping',
    hasArray: ['CATEGORIES']
  },
  {
    path: 'src/pages/inventory/add.vue',
    module: 'inventory.add',
    navKey: 'nav.inventoryAdd',
    hasArray: ['categories']
  },
  {
    path: 'src/pages/inventory/list.vue',
    module: 'inventory.list',
    navKey: 'nav.inventoryList'
  },
  {
    path: 'src/pages/recipe/detail.vue',
    module: 'recipe.detail',
    navKey: 'nav.recipeDetail'
  },
  {
    path: 'src/pages/recipe/search.vue',
    module: 'recipe.search',
    navKey: 'nav.recipeSearch'
  },
  {
    path: 'src/pages/private-recipe/add.vue',
    module: 'privateRecipe.add',
    navKey: 'nav.privateRecipeAdd',
    hasArray: ['difficulties']
  },
  {
    path: 'src/pages/private-recipe/list.vue',
    module: 'privateRecipe.list',
    navKey: 'nav.privateRecipeList'
  },
  {
    path: 'src/pages/private-recipe/detail.vue',
    module: 'privateRecipe.detail',
    navKey: 'nav.privateRecipeDetail'
  }
];

/**
 * 使用说明：
 *
 * 1. 复制上面的替换规则到 VSCode 的"查找和替换"对话框
 * 2. 使用正则表达式模式（点击.*按钮启用）
 * 3. 对每个文件执行替换
 * 4. 手动检查并验证语言包 key 是否匹配
 * 5. 在 onShow 钩子中设置 navigationBarTitle
 * 6. 对含有数组的页面，改为 computed() 形式
 *
 * 参考已完成的页面：
 * - profile.vue（参考语言选择 UI）
 * - login.vue（参考表单验证）
 * - dialogue.vue（参考数组和复杂文本）
 */

module.exports = {
  PAGES_TO_CONVERT,
  description: '自动化 i18n 转换参考脚本'
};
