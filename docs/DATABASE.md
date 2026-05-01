# 数据库设计（DATABASE）

> MySQL 8 + SQLAlchemy 2.x，**不引入 Alembic**，启动时 `Base.metadata.create_all()` 自动建表。
> demo 阶段表结构变更允许 drop database 重启。
> 字段尽量与 [API契约文档_MVP.yaml](../API契约文档_MVP.yaml) 的 `components.schemas` 一一对应。

---

## 1. ER 图

```mermaid
erDiagram
  User ||--o{ Inventory : owns
  User ||--o{ Favorite : marks
  User ||--o{ CookingHistory : cooks
  User ||--o{ ShoppingItem : plans
  Recipe ||--o{ RecipeIngredient : contains
  Recipe ||--o{ RecipeStep : has
  Recipe ||--o{ Favorite : favored
  Recipe ||--o{ CookingHistory : cooked

  User {
    string user_id PK
    string username UK
    string password_hash
    string email
    json   preferred_cuisines
    json   preferred_flavors
    string diet_goal
    json   food_allergies
    json   disliked_ingredients
    datetime created_at
    datetime updated_at
  }

  Inventory {
    string  inventory_id PK
    string  user_id FK
    string  ingredient_name
    string  ingredient_category
    decimal quantity
    string  unit
    date    purchase_date
    date    expiry_date
    string  notes
    datetime updated_at
  }

  Recipe {
    string  recipe_id PK
    string  recipe_name
    string  cuisine_type
    string  flavor_type
    string  image_url
    int     cooking_time
    string  difficulty_level
    json    scene_tags
    int     default_servings
    json    nutrition_info
  }

  RecipeIngredient {
    int     id PK
    string  recipe_id FK
    string  name
    decimal quantity
    string  unit
  }

  RecipeStep {
    int     id PK
    string  recipe_id FK
    int     step
    text    description
  }

  Favorite {
    string  favorite_id PK
    string  user_id FK
    string  recipe_id FK
    datetime created_at
  }

  CookingHistory {
    string  history_id PK
    string  user_id FK
    string  recipe_id FK
    int     feedback_score
    json    inventory_updates_json
    datetime cooked_at
  }

  ShoppingItem {
    string  item_id PK
    string  user_id FK
    string  ingredient_name
    decimal quantity
    string  unit
    bool    checked
    string  source_recipe_id
    datetime created_at
  }
```

简化点（相对常规企业级方案）：

- **不建 `DialogueSession` 表**，对话会话用 `app/routers/recommend_api.py` 内的全局 `dict` 保存
- **不建 `HistoryIngredientUsage` 明细表**，扣减明细直接序列化到 `CookingHistory.inventory_updates_json`
- **不使用 MySQL ENUM**，所有 enum 类字段用 `VARCHAR` + 应用层 Pydantic 枚举校验
- 索引只加最必要的几个

---

## 2. 表结构 DDL（草案）

> 以下 DDL 只作设计参考；实际由 SQLAlchemy 模型生成。所有表统一 `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`。

### 2.1 `users`

```sql
CREATE TABLE users (
  user_id              VARCHAR(36)   NOT NULL,
  username             VARCHAR(20)   NOT NULL,
  password_hash        VARCHAR(128)  NOT NULL,
  email                VARCHAR(64)   DEFAULT NULL,
  preferred_cuisines   JSON          NULL,
  preferred_flavors    JSON          NULL,
  diet_goal            VARCHAR(16)   NOT NULL DEFAULT '无',
  food_allergies       JSON          NULL,
  disliked_ingredients JSON          NULL,
  created_at           DATETIME      NOT NULL,
  updated_at           DATETIME      NOT NULL,
  PRIMARY KEY (user_id),
  UNIQUE KEY uk_username (username)
);
```

### 2.2 `inventories`

```sql
CREATE TABLE inventories (
  inventory_id        VARCHAR(36)   NOT NULL,
  user_id             VARCHAR(36)   NOT NULL,
  ingredient_name     VARCHAR(64)   NOT NULL,
  ingredient_category VARCHAR(16)   NOT NULL,
  quantity            DECIMAL(10,2) NOT NULL,
  unit                VARCHAR(16)   NOT NULL,
  purchase_date       DATE          DEFAULT NULL,
  expiry_date         DATE          DEFAULT NULL,
  notes               VARCHAR(255)  DEFAULT NULL,
  updated_at          DATETIME      NOT NULL,
  PRIMARY KEY (inventory_id),
  KEY idx_user_expiry (user_id, expiry_date)
);
```

### 2.3 `recipes`

```sql
CREATE TABLE recipes (
  recipe_id        VARCHAR(36)   NOT NULL,
  recipe_name      VARCHAR(64)   NOT NULL,
  cuisine_type     VARCHAR(16)   NOT NULL,
  flavor_type      VARCHAR(16)   NOT NULL,
  image_url        VARCHAR(255)  DEFAULT NULL,
  cooking_time     INT           NOT NULL,
  difficulty_level VARCHAR(8)    NOT NULL,
  scene_tags       JSON          NULL,
  default_servings INT           NOT NULL DEFAULT 2,
  nutrition_info   JSON          NULL,
  PRIMARY KEY (recipe_id),
  KEY idx_cuisine_flavor (cuisine_type, flavor_type)
);
```

### 2.4 `recipe_ingredients`

```sql
CREATE TABLE recipe_ingredients (
  id        INT AUTO_INCREMENT,
  recipe_id VARCHAR(36)   NOT NULL,
  name      VARCHAR(64)   NOT NULL,
  quantity  DECIMAL(10,2) NOT NULL,
  unit      VARCHAR(16)   NOT NULL,
  PRIMARY KEY (id),
  KEY idx_recipe (recipe_id),
  KEY idx_name (name)
);
```

### 2.5 `recipe_steps`

```sql
CREATE TABLE recipe_steps (
  id          INT AUTO_INCREMENT,
  recipe_id   VARCHAR(36) NOT NULL,
  step        INT         NOT NULL,
  description TEXT        NOT NULL,
  PRIMARY KEY (id),
  KEY idx_recipe_step (recipe_id, step)
);
```

### 2.6 `favorites`

```sql
CREATE TABLE favorites (
  favorite_id VARCHAR(36) NOT NULL,
  user_id     VARCHAR(36) NOT NULL,
  recipe_id   VARCHAR(36) NOT NULL,
  created_at  DATETIME    NOT NULL,
  PRIMARY KEY (favorite_id),
  UNIQUE KEY uk_user_recipe (user_id, recipe_id)
);
```

### 2.7 `cooking_histories`

```sql
CREATE TABLE cooking_histories (
  history_id             VARCHAR(36) NOT NULL,
  user_id                VARCHAR(36) NOT NULL,
  recipe_id              VARCHAR(36) NOT NULL,
  feedback_score         INT         DEFAULT NULL,
  inventory_updates_json JSON        NOT NULL,
  cooked_at              DATETIME    NOT NULL,
  PRIMARY KEY (history_id),
  KEY idx_user_cooked (user_id, cooked_at)
);
```

`inventory_updates_json` 中保存的数组结构（与契约 `HistoryCreateData.inventory_updates` 对齐）：

```json
[
  {
    "inventory_id": "inv_001",
    "ingredient_name": "鸡蛋",
    "before_quantity": 8,
    "after_quantity": 5,
    "unit": "个"
  }
]
```

### 2.8 `shopping_items`

```sql
CREATE TABLE shopping_items (
  item_id          VARCHAR(36)   NOT NULL,
  user_id          VARCHAR(36)   NOT NULL,
  ingredient_name  VARCHAR(64)   NOT NULL,
  quantity         DECIMAL(10,2) NOT NULL,
  unit             VARCHAR(16)   NOT NULL,
  checked          TINYINT(1)    NOT NULL DEFAULT 0,
  source_recipe_id VARCHAR(36)   DEFAULT NULL,
  created_at       DATETIME      NOT NULL,
  PRIMARY KEY (item_id),
  KEY idx_user (user_id)
);
```

---

## 3. 字段对契约 schema 的映射

| 契约 schema | 数据库表 | 备注 |
| --- | --- | --- |
| `UserProfile` | `users` | `user_id` 用 UUID4；偏好类字段以 JSON 数组存 |
| `InventoryItem` | `inventories` | `status` 是**计算字段**，不存库 |
| `RecipeSummary` / `RecipeDetail` | `recipes` + `recipe_ingredients` + `recipe_steps` | 详情查询时 JOIN 三表组装 |
| `RecipeIngredient` | `recipe_ingredients` | `quantity` 用 `DECIMAL(10,2)` 避免浮点误差 |
| `FavoriteItem` | `favorites` JOIN `recipes` | `recipe_name` `image_url` 等响应时回填 |
| `HistoryRecord` | `cooking_histories` JOIN `recipes` | 同上 |
| `HistoryCreateData.inventory_updates` | `cooking_histories.inventory_updates_json` | 直接 JSON 反序列化 |
| `ShoppingItem` | `shopping_items` | — |

---

## 4. 计算字段：`Inventory.status`

服务端在响应时按以下规则即时计算（不写库）：

```python
def calc_status(item, today=date.today()) -> str:
    # 5 个枚举与契约对齐: fresh / low / empty / expiring / expired
    if item.expiry_date and item.expiry_date < today:
        return "expired"
    if item.quantity <= 0:
        return "empty"
    if item.expiry_date and (item.expiry_date - today).days <= 3:
        return "expiring"
    if item.quantity < LOW_THRESHOLD.get(item.unit, 1):
        return "low"
    return "fresh"
```

`LOW_THRESHOLD` 在 demo 中可以一个简化字典（`{"个": 2, "克": 100, "毫升": 100}`），后续再细化。

---

## 5. 索引策略

只加 demo 必需的 3 类索引：

| 索引 | 用途 |
| --- | --- |
| `inventories(user_id, expiry_date)` | 首页快过期食材排序、推荐时按用户拉库存 |
| `favorites(user_id, recipe_id) UNIQUE` | 防重复收藏 + 取消收藏支持按 recipe_id 查 |
| `recipes(cuisine_type, flavor_type)` | `recipe/search` 过滤 |

其余字段不加索引，等数据量真起来再说。

---

## 6. 主键策略

- 所有主键统一用 `VARCHAR(36)` + UUID4，**不用自增整数**
- 业务上方便对外暴露、调试、跨表外键
- `recipe_ingredients` `recipe_steps` 是从属明细，用自增 `INT` 主键即可

---

## 7. 字符集与时区

- 字符集：`utf8mb4`，避免 emoji / 生僻字坑
- 时区：MySQL 容器默认 UTC，Python 端用 `datetime.utcnow()` 写入；客户端展示由前端按本地时区格式化
- 所有 `DATETIME` 字段不带时区（`TIMESTAMP` 在 MySQL 与 Python 行为不一致，避开）
