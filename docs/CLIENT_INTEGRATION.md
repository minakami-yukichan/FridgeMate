# 客户端联调指南（CLIENT INTEGRATION）

> 给 Android / iOS 客户端同学看的最小够用版本，以 [API契约文档_MVP.yaml](../API契约文档_MVP.yaml) 为唯一真源。
> 后端是 Python + FastAPI，自动生成 Swagger，可直接打开调试。

---

## 1. 基础信息

| 项 | 值 |
| --- | --- |
| BaseURL（本机） | `http://localhost:8080` |
| BaseURL（局域网联调） | `http://<后端机器局域网IP>:8080` |
| Swagger UI | `http://<host>:8080/docs` |
| OpenAPI JSON | `http://<host>:8080/openapi.json` |
| 路径前缀 | 所有接口路径自带 `/api`（BaseURL 不含） |
| 数据格式 | 请求/响应均为 `application/json; charset=utf-8` |
| 时间格式 | `date` 用 `YYYY-MM-DD`；`date-time` 用 ISO8601（如 `2026-05-01T12:30:00`） |

> 模拟器 / 真机连本机后端：
> - Android 模拟器：用 `10.0.2.2` 代替 `localhost`
> - iOS 模拟器：可直接 `localhost`
> - 真机：用后端机器的局域网 IP，确保在同一 Wi-Fi

---

## 2. 鉴权流程

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: POST /api/user/register
  S-->>C: { code:0, data:{ user_id, username } }
  C->>S: POST /api/user/login
  S-->>C: { code:0, data:{ access_token, expires_in:7200, ... } }
  C->>S: GET /api/inventory  (Authorization: Bearer <token>)
  S-->>C: { code:0, data:{ list:[...], total, ... } }
```

- 登录成功后客户端**本地保存** `access_token`（如 Keychain / EncryptedSharedPreferences）
- 后续所有非 register/login 接口都加 header：`Authorization: Bearer <access_token>`
- 拿到 `code=4010` 视为 token 失效，跳回登录页

---

## 3. 统一响应规范

所有接口统一返回：

```json
{ "code": 0, "message": "ok", "data": { /* 业务数据，可能为 null */ } }
```

客户端建议封装一个网络层：

1. HTTP 状态非 2xx → 走 `code=5001` 通用网络错误流程
2. HTTP 2xx 但 `code!=0` → 按 `code` 表分发提示
3. `code=0` → 取 `data` 给业务层

---

## 4. 错误码表

| code | 含义 | 客户端建议处理 |
| --- | --- | --- |
| `0` | success | 走正常分支 |
| `4000` | bad request（参数错误） | toast `message`，让用户改输入 |
| `4010` | unauthorized（未登录 / token 失效） | 清本地 token + 跳登录页 |
| `4040` | not found | toast “内容不存在”，刷新当前页 |
| `5000` | LLM service unavailable | 仅 `recommend/by-dialogue`、`inventory/dialogue-update` 会出现，提示“智能助手暂不可用” |
| `5001` | internal server error | toast “服务异常，请稍后重试” |

---

## 5. 分页规范

凡是列表类接口（库存、收藏、历史、菜谱搜索、购物清单）都遵循：

请求参数：

- `page`：页码，默认 `1`
- `page_size`：每页条数，默认 `20`，最大 `100`

响应 `data`：

```json
{
  "list": [ /* 业务对象 */ ],
  "total": 123,
  "page": 1,
  "page_size": 20,
  "has_more": true
}
```

客户端实现下拉刷新 / 上拉加载时，用 `has_more` 判断是否还有下一页。

---

## 6. 关键接口 cURL 示例

> 把 `<TOKEN>` 替换为登录返回的 `access_token`。

### 6.1 注册 + 登录

```bash
curl -X POST http://localhost:8080/api/user/register \
  -H 'Content-Type: application/json' \
  -d '{"username":"zhangsan","password":"123456","email":"zhangsan@example.com"}'

curl -X POST http://localhost:8080/api/user/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"zhangsan","password":"123456"}'
```

### 6.2 添加库存 + 列表

```bash
curl -X POST http://localhost:8080/api/inventory/add \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <TOKEN>' \
  -d '{
    "ingredient_name":"鸡蛋",
    "ingredient_category":"其他",
    "quantity":8,
    "unit":"个",
    "purchase_date":"2026-04-30",
    "expiry_date":"2026-05-15"
  }'

curl 'http://localhost:8080/api/inventory?page=1&page_size=20' \
  -H 'Authorization: Bearer <TOKEN>'
```

### 6.3 基于库存推荐

```bash
curl -X POST http://localhost:8080/api/recommend/by-inventory \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <TOKEN>' \
  -d '{"limit":10,"only_in_stock":false,"prioritize_expiring":true}'
```

响应核心字段：

```json
{
  "code": 0,
  "data": {
    "recommendations": [
      {
        "recipe_id": "...",
        "recipe_name": "番茄炒蛋",
        "match_rate": 1.0,
        "missing_ingredients": [],
        "reason": "匹配率 100%，使用了你即将过期的 番茄",
        "cooking_time": 10,
        "difficulty_level": "简单"
      }
    ],
    "expiring_alerts": [ /* InventoryItem[] */ ]
  }
}
```

### 6.4 多轮对话推荐

第 1 轮（首轮 `session_id` 传 null）：

```bash
curl -X POST http://localhost:8080/api/recommend/by-dialogue \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <TOKEN>' \
  -d '{"session_id": null, "message":"今晚吃什么？"}'
```

可能返回 `stage=clarifying`：

```json
{
  "code": 0,
  "data": {
    "session_id": "sess_xxx",
    "stage": "clarifying",
    "system_reply": "想吃什么菜系？预计几个人？",
    "suggested_questions": ["川菜还是粤菜？","几个人吃？","希望多久搞定？","清淡还是重口？"],
    "collected_requirements": { "cuisine": null, "flavor": null, "servings": null, "max_time": null, "diet_goal": null, "scene_tags": [] },
    "recommendations": null
  }
}
```

第 2 轮（带上 `session_id`）：

```bash
curl -X POST http://localhost:8080/api/recommend/by-dialogue \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <TOKEN>' \
  -d '{"session_id":"sess_xxx","message":"川菜，偏辣，两人，30分钟内"}'
```

槽位齐时返回 `stage=result` + `recommendations`。

> 服务端进程重启会清空会话；找不到 session 时按首轮处理，无需客户端额外感知。

### 6.5 做完一道菜（含 adjustments）

```bash
curl -X POST http://localhost:8080/api/history/add \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <TOKEN>' \
  -d '{
    "recipe_id":"rec_001",
    "feedback_score":5,
    "adjustments":[
      {"inventory_id":"inv_001","actual_used":2}
    ]
  }'
```

响应核心字段：

```json
{
  "code": 0,
  "data": {
    "history_id": "hist_xxx",
    "inventory_updates": [
      {
        "inventory_id": "inv_001",
        "ingredient_name": "鸡蛋",
        "before_quantity": 8,
        "after_quantity": 6,
        "unit": "个"
      }
    ]
  }
}
```

注意：**任一食材库存不足，整体接口失败返回 `code=4000`，不产生部分扣减**。

---

## 7. 联调小贴士

1. **先打 Swagger 自测**：`/docs` 里可以一键试每个接口，`Authorize` 输入 `Bearer <TOKEN>`
2. **网络 SDK 选型**：iOS 推荐 `URLSession` / Alamofire；Android 推荐 OkHttp + Retrofit + Moshi/Gson
3. **统一拦截器**：把 `Authorization` 注入、`code` 分发、4010 跳登录都放在拦截器里，业务代码只看 `data`
4. **建议封装 `ApiResponse<T>` 泛型类**，与 `code/message/data` 一一对应
5. **图片字段** `image_url` 在 demo 阶段大概率为 `null`，UI 要做兜底占位图
6. **下拉刷新 / 翻页** 统一用 `page` + `has_more`
7. **LLM 接口** 可能耗时 1~3 秒，加 loading + 超时保护（建议 15s 超时）
8. **推荐结果** 如果是空数组，UI 要给 “暂无可做的菜，去添加食材吧” 引导

---

## 8. 常见问题（FAQ）

**Q: 注册成功了，但登录返回 4010？**
A: 检查请求体 `username` `password` 是否传的纯字符串，不要带空格。

**Q: 添加库存成功，但首页推荐还是空？**
A: 推荐依赖菜谱库种子数据。请联系后端确认种子是否已 `python -m app.seed_data.load`。

**Q: 对话推荐一直返回 5000？**
A: 后端 `OPENAI_API_KEY` 没配置或网络不通。可让后端临时放空跑“基于库存推荐”的兜底版本。

**Q: 历史记录里 `inventory_updates` 字段为空？**
A: 这是接口当时对库存的扣减明细。没有 `adjustments` 时按菜谱默认 `quantity` 扣减。
