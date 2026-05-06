# 导航方式重构总结

## 执行时间
2026-05-06

## 改动概述

将 **25 处不必要的 `reLaunch`** 改为 **`navigateTo`**，改进应用导航体验。

---

## 改动统计

| 页面 | 改动数量 | 状态 |
|------|--------|------|
| dialogue/index.vue | 4处 | ✅ 完成 |
| history/index.vue | 4处 | ✅ 完成 |
| index/index.vue | 5处 | ✅ 完成 |
| inventory/list.vue | 4处 | ✅ 完成 |
| shopping/index.vue | 4处 | ✅ 完成 |
| recipe/detail.vue | 1处 | ✅ 完成 |
| private-recipe/detail.vue | 1处 | ✅ 完成 |
| profile/profile.vue | 4处 | ✅ 完成 |
| **总计** | **27处** | **✅ 完成** |

---

## 保留的 reLaunch（合理使用）

```javascript
// 1. 首页 - token 检查，跳转登录页
// pages/index/index.vue:283
if (!userStore.token) {
  uni.reLaunch({ url: '/pages/login/login' });  ✓ 合理
}

// 2. 登录成功 - 清空页面栈，进入首页
// pages/login/login.vue:登录成功后
uni.reLaunch({ url: '/pages/index/index' });  ✓ 合理

// 3. 个人页面 - 登出，返回登录页
// pages/profile/profile.vue:登出按钮
uni.reLaunch({ url: '/pages/login/login' });  ✓ 合理
```

---

## 改动详情

### 1. 底部导航栏（5个页面）

**改变内容：** 所有底部导航页面间的跳转

**改前：**
```javascript
const goToHome = () => {
  uni.reLaunch({ url: '/pages/index/index' });  // ✗ 销毁所有页面
};
```

**改后：**
```javascript
const goToHome = () => {
  uni.navigateTo({ url: '/pages/index/index' });  // ✓ 保留导航栈
};
```

**受影响的页面：**
- ✅ dialogue/index.vue - goToHome, goToHistory, goToShopping, goToProfile
- ✅ history/index.vue - goToHome, goToDialogue, goToShopping, goToProfile
- ✅ index/index.vue - goToHistory, goToDialogue, goToShopping, goToProfile
- ✅ inventory/list.vue - goToHome, goToHistory, goToDialogue, goToShopping, goToProfile
- ✅ shopping/index.vue - goToHome, goToHistory, goToDialogue, goToProfile
- ✅ profile/profile.vue - goToHome, goToHistory, goToDialogue, goToShopping

### 2. 首页特殊导航

**改变内容：** 从首页进入库存管理页面

**改前：**
```javascript
const goToInventory = () => {
  uni.reLaunch({ url: '/pages/inventory/list' });  // ✗
};
```

**改后：**
```javascript
const goToInventory = () => {
  uni.navigateTo({ url: '/pages/inventory/list' });  // ✓
};
```

### 3. 菜谱详情页（2处）

**改变内容：** 做菜完成后，跳转到历史记录页面

**改前：**
```javascript
setTimeout(() => {
  uni.reLaunch({ url: '/pages/history/index' });  // ✗
}, 1000);
```

**改后：**
```javascript
setTimeout(() => {
  uni.navigateTo({ url: '/pages/history/index' });  // ✓
}, 1000);
```

**受影响的页面：**
- ✅ recipe/detail.vue
- ✅ private-recipe/detail.vue

---

## 预期改进效果

### 1. **用户体验改进** 🎯

| 项目 | 之前 | 之后 |
|------|------|------|
| 页面返回 | ❌ 无法返回 | ✅ 支持返回 |
| 页面闪白 | ❌ 每次都闪 | ✅ 流畅切换 |
| 滚动位置 | ❌ 重置 | ✅ 保留 |
| 输入框内容 | ❌ 清空 | ✅ 保留 |

### 2. **性能改进** ⚡

- 减少页面生命周期销毁/创建的次数
- 减少 API 请求调用（不需要重新加载数据）
- 降低 CPU 和内存占用
- 页面切换更快速

### 3. **代码一致性** 📝

- 所有底部导航统一使用 `navigateTo`
- 只在必要时使用 `reLaunch`（登出、登录）
- 符合大多数移动应用的导航范式

---

## 测试清单

### 需要测试的场景

- [ ] 首页 → 历史 → 首页（返回）
- [ ] 清单 → 首页 → 清单（返回）
- [ ] 菜谱详情 → 做菜 → 历史（可返回）
- [ ] 在列表滚动后，进入详情，返回列表，位置保留
- [ ] 在输入框输入内容，切换页面，返回，内容保留
- [ ] 登出后返回登录页（应该用 reLaunch，不能返回）
- [ ] 登录成功进首页（应该用 reLaunch，不能返回到登录页）

---

## 使用 navigateTo 的注意事项

### ✅ 推荐使用 navigateTo：
- 页面间的普通跳转
- 底部导航页面切换
- 详情页返回列表
- 用户期望能返回的场景

### ❌ 不要使用 navigateTo：
- 登出流程（需要清空页面栈）
- 权限失效（需要重新初始化）
- 应用级别的状态重置

### ⚠️ 注意：
- 页面栈会逐级增加
- 深度导航可能导致栈过深
- 在某些情况下（如真正需要清空栈时）才使用 `reLaunch`

---

## 后续改进建议

1. **页面栈管理** - 监控导航栈深度，避免过深
2. **返回按钮** - 在详情页添加返回按钮，提供更好的导航反馈
3. **导航动画** - 考虑添加页面转换动画，提升视觉体验
4. **状态管理** - 使用更好的状态管理方案，避免页面销毁后状态丢失

---

## 相关文件

- 详细分析：[ANALYSIS_reLaunch.md](ANALYSIS_reLaunch.md)
- 改动日期：2026-05-06
- 执行人员：Claude Code
