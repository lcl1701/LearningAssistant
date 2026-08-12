# 飞书开放平台配置教程

> 适用场景：**个人账号** 或 **公司飞书用户** 均可
> 完整流程：创建团队（如需要）→ 创建应用 → 开启机器人 → 获取凭证 → 配置事件 → 上线

---

## 第一步：准备飞书账号

### 情况 A：你有公司飞书账号
直接跳到 **第二步** 创建应用即可。

### 情况 B：你只有个人飞书账号（推荐方案）
飞书个人版本身不能创建应用，但你可以**免费创建一个个人团队**，以团队身份创建应用：

1. 打开飞书客户端，点击左侧 **「工作台」**
2. 点击右上角 **「创建团队」**（或通过 [飞书管理后台](https://www.feishu.cn/admin) 创建）
3. 填写团队信息：
   - **团队名称**：`我的学习`（或任意名字，如 `个人空间`）
   - **团队规模**：选「1-10人」
   - **行业**：选「其他」
4. 创建完成后，你就拥有了一个**免费的飞书团队空间**，可以作为该团队的管理员来创建应用

> **为什么要创建团队？**
> 飞书开放平台要求应用必须归属于一个「企业/团队」。个人账号没有团队归属，所以需要创建一个。这只是形式上的需要，你仍然是唯一的成员和使用者。

---

## 第二步：创建飞书应用

1. 打开浏览器访问 **[飞书开放平台](https://open.feishu.cn)**（建议用 Chrome/Edge）
2. 点击右上角 **「创建应用」** → 选择 **「企业自建应用」**
3. 填写应用信息：
   - **应用名称**：`学习助手`（或你喜欢的名字）
   - **应用描述**：`自动整理文章，构建个人知识库`
   - **头像**：可上传一个机器人图标（可选）
4. 点击 **「确定创建」**

> 创建完成后，应用状态为「开发中」，只有你能看到和使用

---

## 第三步：开启机器人能力

1. 在应用左侧菜单，点击 **「添加能力」** → **「机器人」**
2. 开启后，页面会显示机器人配置项

---

## 第四步：获取凭证（App ID & App Secret）

1. 左侧菜单点击 **「凭证与基础信息」**
2. 你会看到两个关键字段：

   | 字段 | 说明 | 用途 |
   |------|------|------|
   | **App ID** | 应用的唯一标识 | 填到 `.env` 的 `FEISHU_APP_ID` |
   | **App Secret** | 应用的密钥 | 填到 `.env` 的 `FEISHU_APP_SECRET` |

3. 点击 App Secret 旁边的 **「查看」**，复制它

   > **App Secret 只显示一次**，建议立即复制保存

---

## 第五步：配置事件订阅（接收消息的关键）

这一步让飞书能把用户发给机器人的消息推送到你的后端服务。

### 5.1 添加事件

1. 左侧菜单点击 **「事件与回调」**
2. 点击 **「添加事件」**
3. 搜索并添加以下事件：

   | 事件 | 说明 | 是否必需 |
   |------|------|---------|
   | **接收消息 `im.message.receive_v1`** | 接收用户发给机器人的消息 | 必需 |
   | **机器人进群 `im.chat.member.bot.added_v1`** | 机器人被拉入群聊时通知 | 可选 |

4. 添加后点击 **「确定」**

### 5.2 配置请求网址 URL

此时你需要一个**公网可访问的 HTTPS 地址**来接收飞书推送的事件。

#### 方案 A：使用 localtunnel（开发测试用，推荐最快）

```bash
# 一行命令启动隧道（无需安装，npx 帮你自动下载运行）
npx localtunnel --port 8000

# 输出示例：
# your url is: https://xxx.loca.lt
```

然后在飞书后台「事件与回调」页面，将 **「请求网址 URL」** 设置为：

```
https://xxx.loca.lt/api/v1/webhook/feishu
```

> localtunnel 每次重启 URL 会变，需要重新配置。如果希望固定 URL：
> ```bash
> npx localtunnel --port 8000 --subdomain grill-me
> ```

#### 方案 B：使用 ngrok（更稳定）

```bash
# 1. 下载 ngrok: https://ngrok.com/download
# 2. 启动隧道
ngrok http 8000

# 你会看到一个固定分配的公网 URL，例如：
# https://a1b2c3d4.ngrok.io
```

然后在飞书后台配置：

```
https://a1b2c3d4.ngrok.io/api/v1/webhook/feishu
```

#### 方案 C：部署到公网服务器

如果你有公司公网服务器，直接将服务部署上去：

```
https://your-server.com/api/v1/webhook/feishu
```

### 5.3 配置 Encrypt Key（可选）

在「事件与回调」页面 → **「Encrypt Key」** 旁点击 **「重置」**。当前版本暂未实现解密，可先不启用。

### 5.4 配置 Verification Token

同样在「事件与回调」页面，复制 **「Verification Token」**，后续可用于验证请求来源（当前版本暂未启用校验）。

---

## 第六步：订阅权限（权限管理）

1. 左侧菜单点击 **「权限管理」**
2. 点击 **「添加权限」**，搜索并添加以下权限：

   | 权限 | 说明 |
   |------|------|
   | `im:message` | 发送消息（必选，让机器人能回复你） |
   | `im:message:send_as_bot` | 以机器人身份发送消息 |
   | `docx:document` | 创建和管理文档（必选，用于创建知识卡片） |
   | `docx:document:create` | 创建文档 |
   | `drive:drive` | 云文档读写（知识库文档存储） |
   | `drive:drive:create` | 创建云文档 |
   | `im:resource` | 上传下载图片 |

3. 点击 **「批量添加」**

---

## 第七步：发布应用

配置完成后，需要发布应用才能生效：

1. 点击右上角 **「发布」** 按钮
2. 在弹窗中填写版本号（如 `1.0.0`）和更新说明
3. 提交发布申请

### 关于审核的说明

- **如果你是企业飞书用户且有管理员权限**：可以直接通过审核
- **如果你是个人创建的团队**：你作为团队管理员，发布时只需确认即可，**无需等待外部审核**
- **如果你是企业用户但没有管理员权限**：提交后联系公司飞书管理员审批

4. 发布成功后，在飞书搜索「学习助手」即可找到机器人

---

## 第八步：配置 .env 文件

回到项目目录，编辑 `.env` 文件：

```bash
# 飞书配置
FEISHU_APP_ID=cli_xxxxxxxxxxxxxxx       # 粘贴你的 App ID
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxx  # 粘贴你的 App Secret
FEISHU_BOT_NAME=学习助手                 # 你的机器人名称
FEISHU_KNOWLEDGE_SPACE_TOKEN=           # 知识库 Token（先留空）
```

---

## 第九步：测试机器人

### 启动服务

```bash
python -m src.main
```

### 测试飞书连通性

```bash
python -c "
import asyncio
from src.services.feishu_client import FeishuClient

async def test():
    client = FeishuClient()
    if not client.is_configured:
        print('FEISHU_APP_ID 或 FEISHU_APP_SECRET 未配置')
        return
    print('Feishu 凭证已配置，尝试初始化客户端...')
    try:
        c = client._get_client()
        print('飞书客户端初始化成功！')
    except Exception as e:
        print(f'连接失败: {e}')

asyncio.run(test())
"
```

### 获取 Chat ID 的方法

1. 启动服务 `python -m src.main`
2. 启动 localtunnel `npx localtunnel --port 8000`
3. 在飞书开放平台配置好事件订阅 URL
4. 给飞书上的「学习助手」机器人发一条消息
5. 查看控制台日志，会看到类似：
   ```
   Received Feishu event: im.message.receive_v1
   Message from xxx: type=text, chat_id=oc_xxxxxxxxxxxx
   ```
6. 复制这个 `oc_xxxxxxxxxxxx` 就是你的 chat_id

---

## 常见问题

### Q: 个人账号创建团队是否需要付费？

不需要。飞书免费版即可创建团队（1-10人），完全免费。

### Q: 应用创建后别人能看到吗？

不会。处于「开发中」状态的应用只有开发者（你）可见。发布后才对团队/企业内成员可见。

### Q: 无法接收到飞书事件推送？

- 检查请求网址 URL 是否**公网可达**
- 检查是否使用了 **HTTPS**（飞书只支持 HTTPS 回调）
- 检查「事件与回调」中是否添加了 `im.message.receive_v1`
- 检查应用是否已**发布**

### Q: localtunnel 连不上？

- 确保服务在运行（`python -m src.main`）
- 换个端口试试：`npx localtunnel --port 8000`
- 或者改用 ngrok

### Q: 消息发送失败？

- 确认 `FEISHU_APP_ID` 和 `FEISHU_APP_SECRET` 填写正确
- 确认已添加 `im:message` 和 `im:message:send_as_bot` 权限
- 确认应用已发布

### Q: 创建文档失败？

- 确认已添加 `docx:document` 和 `docx:document:create` 权限
- 确认应用已发布
- 确认知识库 Token 正确

---

## 参考资料

- [飞书开放平台文档](https://open.feishu.cn/document)
- [飞书机器人指南](https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/bot-v1/overview)
- [localtunnel](https://github.com/localtunnel/localtunnel)
- [ngrok](https://ngrok.com/)
