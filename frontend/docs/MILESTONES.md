# 前端里程碑（MILESTONES）

> 3 个里程碑，完全对齐后端的功能迭代。

---

## 全景

```mermaid
gantt
  title 前端 MVP 里程碑
  dateFormat  YYYY-MM-DD
  axisFormat  %m-%d
  section 基础框架
  M1 基建与登录注册      :m1, 2026-05-02, 1d
  section 核心业务
  M2 库存管理与首页聚合 :m2, after m1, 1.5d
  M3 菜谱展示与做菜闭环 :m3, after m2, 1.5d
  section 智能与延展
  M4 LLM 对话与清单     :m4, after m3, 1d
```

---

## M1 基建与登录注册（1d）

**目标**：项目跑通，完成用户状态闭环。

任务：
- [x] 初始化 `frontend/` 目录脚手架
- [x] 封装 `luch-request` 与 Pinia 持久化
- [x] 创建 `DEVELOPMENT.md` 与 `MILESTONES.md` 对齐后端
- [ ] 页面：`pages/login/login.vue` (登录与注册)
- [ ] 页面：`pages/profile/profile.vue` (个人资料展示与修改)

---

## M2 库存管理与首页聚合（1.5d）

**目标**：食材管理与数据大盘展示。

任务：
- [ ] 页面：`pages/index/index.vue` (接入真实 API，展示今日推荐、库存情况)
- [ ] 页面：`pages/inventory/list.vue` (食材列表，支持状态分类过滤)
- [ ] 页面：`pages/inventory/add.vue` (添加新食材表单)
- [ ] 组件：`RecipeCard.vue` (通用的菜谱推荐卡片)

---

## M3 菜谱展示与做菜闭环（1.5d）

**目标**：菜谱浏览、收藏与扣减库存。

任务：
- [ ] 页面：`pages/recipe/detail.vue` (菜谱详情，包括所需食材与匹配度)
- [ ] 页面：`pages/recipe/search.vue` (搜索结果页)
- [ ] 页面：`pages/history/index.vue` (烹饪历史记录)
- [ ] 联调：在菜谱详情点击“做完了”，调用 `history/add` 触发库存扣减事务。

---

## M4 LLM 对话与清单（1d）

**目标**：智能对话体验与购物功能。

任务：
- [ ] 页面：`pages/dialogue/index.vue` (基于消息流的多轮对话界面)
- [ ] 页面：`pages/shopping/list.vue` (购物清单浏览与更新)
- [ ] 联调：菜谱详情页触发“一键加入购物清单”生成缺失材料。
