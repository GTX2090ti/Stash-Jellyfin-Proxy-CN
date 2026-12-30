# 更新日志

> `CN.x` 为本分支自研版本号（倒序在上）；CN.3 起应用内版本号带 `CN.x` 后缀。CN.x 之前为上游（feldorn/Stash-Jellyfin-Proxy）的发布记录。

### v7.9.2-CN.19 —— 协议层语言改为三层可切换（自研）

**背景**：CN.18 把协议层自生成文案（演员 Overview、媒体库名）的默认值改成了英文。
现改为**可切换**，并把默认值恢复为本分支的历史行为（中文），避免升级后客户端文案突变。

**三层开关**（按请求解析，前者命中即用；`auto` / 空值 / 非法值一律落到下一层）：

```
[player.<name>] protocol_language  >  PROTOCOL_LANGUAGE  >  UI_LANGUAGE  >  中文
```

| 层 | 位置 | 生效方式 |
|---|---|---|
| 按客户端 | Web 界面「播放器 → profile → Client Text Language」，或 `[player.<name>] protocol_language = zh\|en` | 保存即生效 |
| 实例开关 | Web 界面「系统 → Media Client Text Language」，或 `PROTOCOL_LANGUAGE = auto\|zh\|en`（conf / env） | live，无需重启 |
| 界面默认 | `UI_LANGUAGE` | 兜底 |

**改动**：

1. `runtime.py` / `config/bootstrap.py` 新增 `PROTOCOL_LANGUAGE`（默认 `auto`，conf + env + publish）。
2. `mapping/language.py` 改为上述三层解析，兜底为中文。
3. `ui/api.py`：`_P5B_KEYS` 增加 `PROTOCOL_LANGUAGE`（live）；播放器 profile 的读/写接口与
   `[player.*]` 落盘键序增加 `protocol_language`。
4. `ui/templates/index.html` + `ui/static/app.js`：系统页新增「Media Client Text Language」下拉；
   profile 编辑器新增「Client Text Language」下拉（Inherit / 简体中文 / English），列表行显示 `lang: xx`。
5. 文档：`MULTIFILE-AND-I18N.md` §3.5 改为三层可切换说明；README 配置表补充。

**验证**：`tests/unit` 679 例全绿（`test_protocol_language.py` 重写为覆盖三层与回落；
`test_performer_fields.py` 恢复 auto=中文 的历史契约，并新增 `PROTOCOL_LANGUAGE=en` 覆盖用例）。

### v7.9.2-CN.18 —— 协议层语言解耦（自研）

**问题**：协议层有两处代理自己拼出来的字符串直接读 `runtime.UI_LANGUAGE`（一个 Web UI 设置），
且 `auto` 强制中文 —— 与 `MULTIFILE-AND-I18N.md` §3.5「协议响应体里不会混入中文」矛盾；
切换配置界面语言会静默改变所有媒体客户端看到的文案。

**改动**：

1. 新增 `mapping/language.py::protocol_language()`：按请求解析
   `player profile.protocol_language > runtime.UI_LANGUAGE > 英文`；
   `auto` 与任何无法识别的值解析为英文（协议响应默认语言中立）。
2. `players/profiles.py` 新增 `protocol_language` 字段（`zh` / `en` / 空=继承），
   可在 `[player.<name>]` 里按客户端设置；非法值一律回落为「继承」。
3. `mapping/performer.py::_t()` 改走该解析器，不再直读 `UI_LANGUAGE`。
4. `endpoints/views.py` 媒体库名改为 `_LIBRARY_NAMES` 中英表 + `_library_name()`，
   `/Users/{id}/Views` 与 `/Library/VirtualFolders` 都跟随请求语言。
5. `MULTIFILE-AND-I18N.md` §3.5 结论修正；README 配置表补充说明。

**行为变化（需注意）**：默认（`UI_LANGUAGE=auto`）下，演员 Overview 与媒体库名**由中文变为英文**。
要保留中文：`UI_LANGUAGE = zh`（实例级），或 `[player.<name>] protocol_language = zh`（按客户端）。
> **已被 CN.19 取代**：默认恢复为中文，并新增 `PROTOCOL_LANGUAGE` 实例开关，详见上一节。

**验证**：`tests/unit` 677 例全绿（新增 `test_protocol_language.py` 16 例；
`test_performer_fields.py` 中编码旧契约的两例已按新契约更新）。

### v7.9.2-CN.17 —— 同步上游 v7.3.10 → v7.9.2 + 安全收口（自研）

**上游同步**：合并 `upstream/main`（`1419a33`，v7.9.2），共 69 个提交、55 个文件。
基线由 `ef3d017`（v7.3.10）前进到 v7.9.2；应用内版本号改为 `7.9.2-CN.17`
（`pyproject.toml` 仍保持上游基线版本号）。

带上游新能力（节选）：Roku 播放修复（媒体源下发 `VideoType`，#41）、海报与背景图
缓存分键（v7.9.1）、剧集/季独立封面 + 按日期编号 + 部分日期补全（v7.9.0）、
Infuse 收藏轨与 Series Recently Added（v7.8.0）、全库 Recently Added（v7.7.0）、
厂商/标签作为 Cast & Crew（v7.6.0）、观看状态读写开关（v7.5.0）、播放列表排序
持久化 + SenPlayer 上一集/下一集（v7.4.0）、请求级 player profile
（`middleware/profile.py`，ContextVar）。

**冲突处理**（9 个文件，两侧功能都保留）：

- `app.py` / `players/profiles.py` / `mapping/scene.py` / `endpoints/items.py` /
  `endpoints/search.py` / `tests/unit/test_scene_mapping.py` / `ui/static/app.js`：
  取并集——CN 的 `studio_type`、多文件版本名、章节、相似推荐、`performer_fields`
  共享构造器、i18n 文案，加上游的 profile 开关、episode art、series numbering、
  Cast & Crew、`/Items?Ids=` 非场景 id 兜底。
- `__init__.py`：版本号 `7.9.2-CN.17`。
- `README.md`：保留 CN 中文首页（上游英文改动落在 `README.en.md`，本次未覆盖）。

**合并后修复**（由上游新测试暴露，均为真实缺陷）：

1. `endpoints/views.py::_compute_nextup`：并发改造遗留两处 bug——查询模板外层花括号
   未转义，`.format()` 抛 `KeyError`；`_key()` 引用了未定义的 `studio_id`。
2. `mapping/performer.py`：生日/忌日改走 `util.dates.premiere_timestamp`，
   Stash 只存 `YYYY` / `YYYY-MM` 时不再下发畸形时间戳（Infuse 会整条拒收）。
3. `endpoints/folder_series.py::as_series_shape`：`studio_type` 为 `Studio` /
   `CollectionFolder` 的客户端（SenPlayer / Yamby）同样改写为 `Series`，
   否则 `folders_as_series` 失效、失去上一集/下一集队列。
4. `tests/unit/test_image_cache.py`：`IMAGE_TAG` 轮换用例改用 `monkeypatch`，
   不再污染后续用例（上游 `test_series_numbering` 断言历史默认值 `img`）。

**安全收口**（上一个提交 `69dd8d6`）：配置面 Basic 鉴权、媒体鉴权开关、代理头信任
开关、配置原子写、下载文件名编码等。

**验证**：`tests/unit` 661 例全绿（合并前 461）。**未做真机 / NAS 验收**。

### v7.3.10-CN.16 —— 章节缩略图 + 拖动预览（Trickplay）（自研）

**新增**：把 Stash 已生成的两类预览资产接到客户端的两个可视面上（**无新增配置项、
无新外部依赖**）。

1. **章节缩略图**——章节时间轴旁的小图。Stash 打 marker 时会同时存一张截图，
   代理经 `GET /Items/{id}/Images/Chapter/{index}` 按章节序号回取
   `/scene/{sceneId}/scene_marker/{markerId}/screenshot`；详情 DTO 的 `Chapters[i]`
   新增 `ImageTag`，客户端用「tag + 索引」构造图片 URL（`chapterCardBuilder`）。
   章节列表与图片端点共用 `mapping.markers.chapter_markers`，索引 1:1 对应、不会错位。
2. **拖动预览（Trickplay）**——进度条拖动时的缩略图。解析 Stash 的 `_sprite.jpg`
   （`ceil(sqrt(n))²` 方形雪碧图）与 `_thumbs.vtt`（每格像素矩形）得到 Jellyfin 所需的
   `Width/Height/TileWidth/TileHeight/ThumbnailCount/Interval`，经
   `GET /Videos/{id}/Trickplay/{width}/tiles.m3u8`（HLS 图集清单）+ `{index}.jpg`
   （雪碧图本体）下发。VTT 解析为纯文本，复用现有 TTL 缓存，不引入 ffmpeg/Pillow 新用途。

**降级语义**（一切失败都退回「上游没有该数据」的既有表现）：
- scene 无 marker → `Chapters[]` 不带 `ImageTag`、图片端点 404，客户端回退通用章节图标；
- 无 sprite / VTT 不可解析 / Stash 失败 → 详情 DTO 不带 `Trickplay` 键、拖动端点 404，
  与「sprites 从未生成」的 Jellyfin 服务器逐字节同形；
- 越界/非数字索引、非 `scene-` id → 404。

**顺带修正**：`middleware/logging.is_playback_path` 显式排除
`/Videos/{id}/Trickplay/…`。这类图集请求此前会被计入 Dashboard 的实时流表（每次拖动
一个幻影流记录 + 一次多余 `get_scene_info` 查询）。现由
`test_videos_route_versions.py::test_every_registered_videos_route_is_classified_consistently`
自动校验每个 `/Videos/…` 路由的分类一致性。

**验证**（自测）：新增 `tests/unit/test_trickplay.py`（VTT→几何、Stash URL 重定向、
m3u8 清单体、Trickplay 清单结构、两端点行为、路径分类）与 `test_media_markers.py`
新增的章节 `ImageTag` / 章节图片端点用例；`test_media_markers.py`、
`test_similar_scenes.py` 中既有的章节断言已同步 `ImageTag`。`tests/unit` 456 例全绿；
语法门禁（58 文件 py3.11）与 i18n 审计（388 键）通过。

**已知边界**：真机效果待验——需先具备（1）带 marker 的场景（本库 `findSceneMarkers.count = 0`，
章节本来就空，属正确降级）与（2）已生成 sprite 的场景（Stash 需在
「Settings → Library → Generate：Preview/Sprites」开启并有媒体扫描过）。二者到位后即可在
客户端看到章节缩略图与拖动预览。

### v7.3.10-CN.15 —— 修 CN.14 在真机 Stash 上打不开的三处 GraphQL（自研）

**现象**（180 NAS，Stash v0.31.1 实机，CN.14 镜像）：单测 423 例全绿、CI 构建成功，
真机却是一片 404 与空页——

* `/Items/{id}`、`/Users/{uid}/Items/{id}`、`/Videos/{id}` **全部 404**（详情页打不开、
  播放前拿不到 MediaSources）；`/Items?ids=` 返回空页。日志 5 分钟 34 条 ERROR。
* `/Items/Suggestions` `TotalRecordCount: 0`（推荐轨仍然空白）。
* 容器型 `/Users/{uid}/Items/studio-93|performer-1|tagitem-645/InstantMix` 一律 `Items: []`。

**根因**（三处，都是「查询文档 Stash 直接拒收」，而单测把取数函数整只 monkeypatch 掉了，
所以查询文本从没被真正执行过）：

1. `Scene` 类型没有 `markers` 字段，真名是 `scene_markers`（对 0.31.1 做 schema 内省确认：
   `Scene` 只有 `scene_markers`；`markers` 报 `Cannot query field "markers" on type "Scene"`）。
   CN.14 在 `stash/scene.py`、`/Items?ids=` 的 `scene_detail_fields`、详情 DTO 的
   `scene_fields` 三处都写了 `markers { … }`，于是**整条详情查询** 400——不只是章节为空，
   而是详情/`/Videos/{id}` 一起挂掉。
2. `_paged_scenes` 把 `scene_filter_clause_for_parent()` 返回的 clause 又包了一层
   `scene_filter: { … }`，产出 `scene_filter: { scene_filter: { … } }` →
   `Field "scene_filter" is not defined by type "SceneFilterType"`。同文件里的
   `similar_items_for` 一直是原样插入的，CN.14 新函数抄漏了这层约定。
3. `_paged_scenes` 无条件声明 `$ids: [ID!]`，而 Suggestions、全库 InstantMix 是无 clause
   调用，正文里不引用它 → `Variable "$ids" is never used in operation "PagedScenes"`。
   失败后按降级语义返回同形空页，所以只是「空白」，看不见错误。

**修复**：

1. 三处统一改为 **`markers: scene_markers`** 别名——向 Stash 要真字段，响应键仍是
   `markers`，`mapping/markers.py` 与它的 22 例单测零改动。
2. `_paged_scenes` 按 `similar_items_for` 的约定原样插入 clause。
3. 边缘变量**只在 clause 实际引用时才声明并传参**（`$ids` → `[ID!]`），无 clause 时
   退化为 `query CountScenes { findScenes { count } }`。

**新增契约测试**（防同类问题再次只在真机暴露）：
`test_media_markers.py` 扫描 `endpoints/items.py` + `stash/scene.py` 的**源码文本**，
断言不存在裸 `markers {`、且别名恰好 3 处（少一处说明 marker 取数被删掉了）；
`test_similar_scenes.py` 断言 clause-less 查询里不出现 `$ids`/`scene_filter`，
容器型查询里 `scene_filter:` 只出现一次且 `$ids: [ID!]` 已声明。

**验证**（180 NAS 热补丁 + 重启，容器内版本 7.3.10-CN.15）：
详情三端点 200/2680 字节并带 `MediaSources` + `RunTimeTicks: 26552000000`；
`/Items/scene-11/PlaybackInfo` 返回真实 Path；Suggestions 2189 条、出 10 项；
InstantMix 容器型 studio-93=1 / performer-1=26 / tagitem-645=3；Similar 8 条；
Views/列表/搜索/厂商详情无回归；6 分钟 **0 条 ERROR、0 个 404/500**。

**已知边界**：`/MediaSegments/{id}` 与 `Chapters[]` 的真机效果仍无法验证——这台库的
scene marker 总数为 **0**（`findSceneMarkers.count = 0`），空是正确降级。要打样验证需先
在 Stash 里给某个场景建 marker。另：Stash 0.31.1 的 `SceneMarker` 已带 `end_seconds`，
CN.14 按「只存起点、终点取下一个 marker」设计的逻辑依旧成立，暂不改动。

### v7.3.10-CN.14 —— Stash 标记点双向打通 + 场景推荐/随机播放（自研）

**痛点**：Stash 里手工打的 scene markers（片头/片尾/章节点）在客户端完全
不可见；客户端详情页的「More Like This」轨道、播放器的随机播放、以及
Streamyfin/Roku 的 Suggestions 推荐轨全部命中空 stub（见
`endpoints/stubs.py` 的 `endpoint_similar` / `endpoint_instant_mix` /
`endpoint_items_suggestions` / `endpoint_media_segments`）。Stash 没有
"相似场景"关系，但它有完整的演员/标签/厂商图——可以自己算。

**功能一：Markers → 章节 + 跳过片段**

1. **详情 DTO 新增 `Chapters[]`**：`/Items/{id}`、`/Videos/{id}`、
   `/Items?ids=` 三类详情形查询的 GraphQL 字段加入 `markers`，新增
   `mapping/markers.py` 把**全部** marker 映射成 Jellyfin 章节点
   （`StartPositionTicks` + `Name`，按秒排序、同秒去重、名称回退
   primary tag → `Chapter N`）。客户端播放器时间线直接出现章节跳转。
   列表查询不取 markers，列表行负载零变化。
2. **`/MediaSegments/{id}` 返回带类型的跳过区间**：marker 按
   primary tag / 标签 / 标题做词边界分类，映射到 Jellyfin 10.10 的
   五种 `MediaSegmentType`（Intro / Outro / Commercial / Recap /
   Preview，另含 cold open、opening/closing credits 等短语），
   Infuse/Swiftfin 据此显示「跳过片头/片尾」按钮。Stash 只存起点，
   区间终点取下一个 marker 的起点，最后一个取场景时长——与 Jellyfin
   官方 Chapter Segments Provider 同约定。无法分类的 marker（如
   "Hottest"）只进章节、不进跳过区间。
3. 多文件 id（`scene-7-f99`）自动剥离 `-f` 后缀查所属场景；非场景
   id / 查询失败 / 无 marker 一律返回 `{"Items": []}`，与旧 stub 同形。

**功能二：场景级 Similar / InstantMix / Suggestions**

4. **相似场景评分**：`/Items/{scene}/Similar` 不再空返回。先查种子
   场景的演员/标签/厂商边，再并发拉三路候选池（共享演员 120 / 共享
   标签 120 / 同厂商 60，种子边各取前 25 个），内存打分——
   共享演员 ×3、共享标签 ×1、同厂商 ×1，排除自身，按分数→日期→id
   排序。容器 id 仍走 `similar_items_for` 且保留 Yamby 宽页（200）
   逻辑；**场景轨严格尊重客户端 Limit**（Yamby 固定 Limit=10 在这里
   本来就是对的，不做宽页）。
5. **InstantMix 随机播放**：场景 id → 相关池洗牌；容器 id
   （studio-/performer-/group-/tagitem-）→ 容器内随机；其他 → 全库
   随机（Stash `sort: "random"`）。补注册用户作用域路由
   `/Users/{uid}/Items/{id}/InstantMix`（与 Similar 同先例）。
6. **Suggestions 填充**：`/Items/Suggestions` 从空壳改为「最近添加」
   场景分页（代理没有比 Stash 更丰富的推荐模型，最近添加是诚实填充），
   Streamyfin / Roku 的推荐轨不再空白。

**无新增配置项**：功能全部数据驱动——场景没有 marker / 没有图边，
响应与旧版逐字节一致。降级语义与多文件特性相同：任何 Stash 查询失败
都记 warning 后返回同形空页，不报错。

**验证**：新增 `tests/unit/test_media_markers.py`（22 例：分类词边界
与短语优先级、章节排序/去重/命名回退、区间终点规则、DTO 集成、
MediaSegments 端点与多文件 id）、`tests/unit/test_similar_scenes.py`
（27 例：评分排序/自身排除/分页/缺种子/无边种子、三类 InstantMix、
Suggestions，并含 5 例走真实 ASGI 应用 + 鉴权中间件的 HTTP 冒烟）；
更新 `test_similar_container_items.py` 中锁定旧「场景 Similar 永远空」
的用例为新的分发断言。全量单测 423 例通过，`compileall` /
py3.11 语法审计 / `i18n_audit` / `node --check` 全绿。

### v7.3.10-CN.13 —— 图片缓存服务端化：ImageTag 一键轮换 + 字节缓存 TTL（自研）

**痛点（README 已知限制原文）**：原生 Jellyfin 客户端（Infuse / Swiftfin /
SenPlayer）按 `(ItemId, ImageTag)` 缓存图片、忽略 HTTP 缓存头，因此
Stash 换图后客户端永远显示旧图——旧版只能靠**重启代理**（且仅媒体库
磁贴参与轮换），个别图片卡死只能清客户端缓存。

**本次改动**：

1. **ImageTag 全局盐（`runtime.IMAGE_TAG`）**：全部 Item 的
   `ImageTags.Primary` / `ImageBlurHashes` 键 / `BackdropImageTags` 从
   静态 `"img"` 改为读取 `runtime.IMAGE_TAG`（默认仍为 `"img"`，升级
   不冲击既有客户端缓存）；媒体库磁贴 `_library_image_tag` 的盐也
   并入该值。
2. **Web UI「Clear Cache」升级为图片刷新**：`POST /api/cache/clear`
   清空全部内存缓存的同时把 `IMAGE_TAG` 轮换为新随机值 → 客户端下次
   轮询列表拿到新 tag，自动全库重新拉图，**无需重启、无需清客户端缓存**。
   响应体新增 `imageTag` 字段供前端展示。
3. **字节缓存 TTL（新配置 `IMAGE_CACHE_TTL_HOURS`，默认 24）**：
   `IMAGE_CACHE` 条目带 `time.monotonic()` 过期时间，过期即回源 Stash
   重新拉取，图片不会无限期冻结；支持配置文件与环境变量，`0` 表示
   禁用字节缓存。
4. **`i18n_audit` 白名单补录**：主题切换按钮 `DAY`/`DARK`/`Theme`/
   `Light theme`/`Dark theme` 按 index.html 注释属"各语言保持一致"
   的视觉标识，补入 `ALLOW_UNTRANSLATED`，门禁恢复全绿。

**验证**：新增 `tests/unit/test_image_cache.py`（9 例：ETag 首次 200、
304 命中、内容变化 200、过期条目跳过、轮换后 tag 变化、GET 拒绝等）；
`test_performer_fields.py` 的 ImageTags 断言同步为 `runtime.IMAGE_TAG`。
全量单测 374 例通过，特征测试通过，`compileall` / `node --check` /
`i18n_audit` 全绿。

### v7.3.10-CN.12 —— 厂商详情 500 修复 + Yamby 厂商页宽轨 + 演员卡中文化（自研）

**修复（500）**：SenPlayer/客户端点厂商（studio）详情
`/Users/{uid}/Items/studio-XX` 全部 500——CN.11 提交的 `items.py` 三处引用
`studio_collection_type`，但定义该函数的 `mapping/image_policy.py` 改动
漏提交，GHCR 镜像内 import 失败（半截推送）。本次补上定义；
`test_studio_collection_type.py`（5 例）与相关单测 44 例全过，
已在 180 NAS 热补丁 + 重启真机验证：错误流归零。

**Yamby 厂商/演员页宽轨**：Yamby 对容器型条目只靠 `/Items/{id}/Similar`
填内容轨且固定 `Limit=10`，厂商页只显示 10 个场景。容器型 id 忽略客户端
Limit，服务 `SIMILAR_CONTAINER_PAGE_LIMIT = 200` 宽页（StartIndex 仍生效）。

**演员卡中文化**：服务端合成的演员 Overview 在 JSON 里已是成品字符串，
前端 i18n.js 改不到——改为按 `UI_LANGUAGE` 在 Python 侧本地化（auto=中文）。

### v7.3.10-CN.11 —— 播放中切换合并视频的版本（自研）

**现象**：合并场景（Stash Merge，一个 scene 挂多个文件）在 SenPlayer 里
能看到多个版本，但**只能在详情页手动切**；进入播放后，播放器里没有版本
切换入口，只能退回详情页重选。

**根因**：`GET /Videos/{id}`（播放前客户端拉取的视频元数据文档）**没有注册
路由**，落到兜底路由 `catch_all`，返回 `{"Items": [], "TotalRecordCount": 0}`。
该接口的 `MediaSources` 因此为空 —— 而客户端正是依据 `MediaSources` 数量
来决定是否渲染播放中的版本切换器。

协议层其实一直是好的，实测均正常：

| 检查项 | 结果 |
|---|---|
| `/Items/{id}/PlaybackInfo` 的 `MediaSources` | 4 个（scene-2887 及 3 个 `-f<fileId>`） |
| 切到非主文件拉流 `Range: bytes=0-1023` | 206 + 正确 `Content-Range` |
| `/Items/{id}` 的 `MediaSources` | 4 个（走 `format_jellyfin_item`） |

也就是说**只有 `/Videos/{id}` 这条路径缺数据**，是纯粹的路由缺口。

**修复**：把 `/Videos/{item_id}` 指向 `endpoint_item_details`（与
`/Items/{id}` 同一处理函数，`format_jellyfin_item` 已会生成完整的多文件
`MediaSources`）。

注册位置有讲究：必须排在**所有** `/Videos/{id}/...` 子路径之后。Starlette
按注册顺序匹配，虽然段数不同不会真的吞掉 `/Videos/{id}/stream`，但顺序
语义应当无歧义 —— 已加断言把这条钉死。

**新增** `tests/unit/test_videos_route_versions.py`（7 项）：路由存在性、
指向正确的处理函数、注册顺序不遮蔽 stream/字幕子路径，以及
「多文件 → 3 个源」「单文件 → 1 个源」「开关关闭 → 1 个源」三组对照断言，
外加顶层 `MediaStreams` / `Container` / `VideoType`（SenPlayer 读取）不被
回归。

**顺带修正**：`build_docker/Dockerfile` 的 `LABEL version` 此前停在
`CN.7`（代码已是 CN.10），而部署前的镜像新鲜度校验正是读这个 label，
陈旧 label 会让校验误判镜像身份 —— 一并对齐到 CN.11。

**第二处：新增路由顺带修掉的「误判为播放」缺陷**

日志中间件用 `"/stream" in path or "/Videos/" in path` 判定播放事件，
用来喂 Web UI 面板的「实时流」表。补上 `/Videos/{id}` 之后，每次
**元数据**请求都会被当成一次播放开始 —— 面板多出幽灵条目，并且每次
多打一次 `get_scene_info` 的 Stash 查询（正是客户端播放前必经的一步，
所以它在热路径上）。

已把判定抽成 `middleware/logging.py::is_playback_path()`，只把真正
投递媒体的路径（`/Videos/{id}/stream…`、`…/Subtitles/…`）算作播放：
`/Videos/{id}` 恰好 3 段，播放类路由都是 4 段以上（`{item_id}` 占位符
本身不含斜杠，文件级 id 形如 `scene-12-f345`）。实测该请求从 22s
降到 0.01s，线上每个 `/Videos/{id}` 少一次 Stash 往返。

**第三处：Web UI 仪表盘窄屏错位 + 白天/黑暗双主题**

*错位根因（三处，均为实测定位，非推测）：*

1. `index.html` 里有 5 处**内联** `style="grid-template-columns: …"` 把列数
   写死。内联样式里加不了媒体查询，所以窄窗口下 4 列状态卡被压到内容宽度
   以下并溢出。
2. `app.css` 里**一个 `@media` 都没有**（实测 0 个），全站无响应式。
3. `.profile-name` 没有任何换行/溢出规则。日文标题不含空格，在
   `min-width: auto` 的 flex 项里撑破容器，把整行顶歪。

*修复：* 布局从 HTML 内联样式移入样式表（这是能加断点的前提），
新增 `.grid-dash` / `.grid-five` / `.grid-two` / `.grid-halves` 四个类，
配 3 个断点（1100px 折 2 列、860px 折 1 列并把侧栏改为横向排布、560px 折 1 列）。
所有轨道使用 `minmax(0, 1fr)` —— 裸 `1fr` 轨道的自动最小值是
`min-content`，长标题会撑破轨道；容器子项另加 `min-width: 0`，
`.profile-name` / `.stat-value` 加 `overflow-wrap: anywhere` 允许在任意
位置断行。实测 430px 视口下 `scrollWidth == clientWidth == 430`（无横向溢出）、
卡片左对齐且纵向堆叠；1000px 折 2 列。

*双主题：* `:root` 保留为深色默认值（禁用 JS 时仍可读），
`html[data-theme="day"]` 覆盖浅色。两个必要的配套调整：

- **浅色强调色必须加深**：深色主题的 `--accent: #00a4dc` 在白底上对比度仅
  约 2.3:1，远低于 WCAG AA 的 4.5:1。改用同色相深色 `#0080b0`；
  `--success` / `--warning` / `--error` 同样各加深一档。
- **浅色卡片必须有阴影**：深色 UI 靠边框分层，浅灰底 (`#f4f6f9`) 上的
  `#fff` 卡片只有边框会显得没有层次。新增 `--shadow` token 并接到
  `.card` / `.stat-card` / `.profile-row`。

另新增 `--on-accent` 变量，取代切换器激活态里写死的 `color: #fff`。
JS 侧同步设置 `documentElement.style.colorScheme`，否则浅色页面里的原生
滚动条与下拉控件仍是深色外观。切换器沿用既有语言切换器的 chip 样式，
`DAY` / `DARK` 标签不进翻译词条（与 `AUTO` / `中文` / `EN` 同一原则）。
新增 `ui/static/theme.js`，在 `<head>` 同步加载并于首次绘制前写入
`data-theme`，避免闪烁；选择存 `localStorage`（键 `sjp.theme`，白名单校验）。

**真机验证**（无头 Edge + CDP，26/26 PASS）：DAY 正文对比度 14.43:1、
DARK 15.08:1；430px 无横向溢出、卡片左对齐；1000px 折两列；重载后主题保持；
无页面异常与控制台错误。

**第四处：演员（Performer）列表字段补全**

`GET /Persons` —— 客户端「演员」网格直接用这个响应渲染 —— 此前只返回
8 个字段（Name / Id / ServerId / Type / ImageTags / ImageBlurHashes /
BackdropImageTags / ChildCount），而详情端点 `GET /Items/performer-{id}`
返回 19 个。于是列表页缺失：

| 字段 | 列表 | 详情 | 缺失后果 |
|---|---|---|---|
| `UserData` | ❌ | ✅ | 收藏心形不亮 |
| `SortName` | ❌ | ✅ | 名称排序错乱 |
| `Overview` | ❌ | ✅ | 卡片无简介 |
| `PremiereDate` / `ProductionYear` | ❌ | ✅ | 列表无出生年 |
| `CommunityRating` | ❌ | ✅ | 无评分 |
| `CollectionType` | ❌ | ✅ | BoxSet 客户端网格不渲染 |
| `IsFolder` / `RecursiveItemCount` | ❌ | ✅ | 类型判断与计数不符 |

协议层并非缺数据：Stash 的 `findPerformers` 一个查询就能取全，只是列表
端点没查、也没组装。

**做法：新增 `mapping/performer.py` 作为唯一构造入口。**

```
performer_fields(performer, item_id, item_type)  → 完整 Jellyfin item
build_overview(performer)                        → 从结构化属性合成简介
PACKET_FIELDS / LIST_FIELDS                      → 详情全量 / 列表精简
```

两个端点都改为调用它，删除 `_fetch_performer_packet` 里约 100 行重复的
Overview 拼装与字段赋值。**抽公共构造器而不是在列表端复制一份** ——
两端点字段曾经不一致，根因正是「各写各的」；共用后不可能再漂移。

`LIST_FIELDS` 省略三围等只有 About 面板读取的字段，使 261 个演员的列表
查询保持便宜。详情端点继续保留**请求里的原始 id**（客户端也会用
`person-302` / `person-performer-302` 访问，书签 id 必须继续可用）。

**实测**（NAS 真机）：`/Persons` key 数 8 → 18，本页 5 个 item 零残缺，
收藏演员 `IsFavorite=True` 正确反映，`/Studios` 与 `/Items` 无回归。
仅 `CommunityRating` / `Genres` 仍缺，属该演员本身无评分无标签，非代码问题。

新增 `tests/unit/test_performer_fields.py`（23 项）：钉住共享构造器输出、
列表端点确实在用它（search / favorites / browse 三个查询分支）、
以及「无收藏时仍须输出 `UserData`」等协议细节。

### v7.3.10-CN.10 —— 厂商收藏读侧补齐 + 性能优化（自研）

**一、厂商（Studio）收藏：写入正常但读不出来**

**现象**：播放器里给厂商点收藏会返回成功，但在厂商列表里心形始终不亮，
收藏页也从不出现厂商。Stash 里其实已经存了 4 个被收藏的厂商。

**根因**（写侧一直是好的，缺口全在读侧）：
1. 厂商列表的 `UserData.IsFavorite` 被**硬编码为 `False`**（三处：
   `items.py` 的 saved-filter 分支与 root-studios 列表、`views.py` 的
   root-studios 视图），且对应 GraphQL 查询根本没取 `favorite` 字段。
2. `IncludeItemTypes=Studio&Filters=IsFavorite` 没有路由，落到
   "Global query skipped"（只认 Movie/Video）而返回空。
3. 客户端收藏页按 item 类型逐条探测。实测 SenPlayer 只请求
   Movie/Series/Season/Episode/Video/BoxSet/Person，**从不请求 Studio**；
   而 BoxSet-only 请求同样被直接跳过 —— 所以厂商没有机会出现在收藏页。

**修复**：
- 三处列表回填 `IsFavorite`，查询补 `favorite` 字段（`search.py` 的
  `/Studios` 接口顺手补齐）。
- 新增 Studio + `Filters=IsFavorite` 路由，走 Stash 的
  `studio_filter: {favorite: true}`。
  ⚠️ 注意：厂商用 `favorite`（Boolean 标量），**不是** 表演者的
  `filter_favorites`；后者传给 `studio_filter` 会 422 校验失败。
- 新增 BoxSet + `Filters=IsFavorite` 轨，返回已收藏厂商（Type 记为
  `BoxSet`，否则客户端会按 include-type 过滤丢掉），使 SenPlayer
  收藏页能看到厂商。厂商收藏走 Stash 原生 `favorite` 布尔，与场景的
  `FAVORITE_TAG` 标签制互不影响。

**二、性能优化**

1. **海报图片客户端缓存（收益最大）**：图片响应原先带
   `Cache-Control: no-store`，明令禁止客户端缓存——播放器每次刷新
   网格都要经 WiFi 重新下载全部海报。改为 **ETag + `Cache-Control:
   no-cache`**（可存储、每次协商复验）：图片未变时客户端收到 304 空响应，
   不再重传图片本体；图片变更后 ETag 变化，自然拿到新图，无过期风险。
2. **列表 count+page 查询并行化**：列表接口原先先 `count` 再取分页数据，
   两次串行往返。`stash/client.py` 新增 `stash_query_pair()`（`asyncio.
   gather`），items.py 中 20 处满足安全条件的站点已并行化，其余 12 处
   （中间含条件分支/额外查询）保守保留串行。
3. **NextUp（继续观看）N+1 串行查询修复**：`views.py` `_compute_nextup`
   原先逐个 SERIES 剧集 studio 串行查全量场景（每 studio 一次往返），
   改为 `asyncio.gather` 并发拉取（`Semaphore(8)` 限流，防止 per_page:-1
   的重查询打满 Stash），N 个剧集的延迟从 N 次往返降为约 1 轮。

**验证**（NAS 真机）：见对应工作日志——图片 304 协商、count+page 单轮
完成、NextUp 并发拉取、厂商收藏与场景/表演者收藏回归全部 PASS。


### v7.3.10-CN.8 —— 配置键大小写归一：海报裁剪等 WebUI 设置重启后回退（自研）

**现象**：WebUI 里改「海报裁剪锚点」即时生效，但容器一重启就回退成默认
`center`；配置文件里同时出现 `poster_crop_anchor = center` 和
`POSTER_CROP_ANCHOR = "right"` 两行。

**根因**：配置键大小写敏感且两端不一致——WebUI 设置页（`ui/api.py`
P5B 表）用 **UPPER_CASE** 写入配置文件，而 bootstrap 读取部分键时用
**lower_case**（如 `poster_crop_anchor`），`load_config` 又不做大小写
归一。于是 WebUI 保存的值写进去了、重启后永远读不回来；且
`save_config_value` 按大小写精确匹配删旧行，残留的小写旧行与新写入的
大写行并存（受「全局键必须在第一个 `[player.*]` 之前」约束，位置还
可能反过来）。

**修复**（`config/loader.py` / `config/bootstrap.py` / `config/helpers.py`）：

1. 新增 `CaseInsensitiveDict`：所有查找按 casefold 归一，后写的行覆盖
   先写的行。bootstrap 在本地覆盖合并完成后将 cfg 包一层——全部
   ~100 个 `cfg.get(...)` 读取点一次性修复，不限于海报锚点。
2. `_line_matches_key` 改为大小写不敏感匹配：保存任一大小写变体时
   会清掉文件里所有变体行再插入一行，存量重复键自愈。
3. 迁移逻辑不受影响（`CONFIG_VERSION` 读取本就大写且 v2 配置不走
   v1→v2 重写路径）。

### v7.3.10-CN.7 —— HosPlayer 收藏演员修复（自研）

1. **根级 Person 查询支持**（`endpoints/items.py`）：HosPlayer 的
   「收藏演员」页发的是无 ParentId 的
   `/Items?IncludeItemTypes=Person&Filters=IsFavorite&Recursive=true`，
   此前落入全局查询分支被 `Global query skipped` 跳过、恒返回空列表。
   现新增 Person 分支：`Filters=IsFavorite` 映射到 Stash 原生
   `performer_filter: {filter_favorites: true}`，普通 Person 查询列出全部
   表演者；分页/排序复用 root-performers 的处理
   （`get_stash_sort_params(context="folders")`）。NAS 真机复现：
   HosPlayer 收藏演员页空 + 代理日志 `Global query skipped - requested
   types ['Person'] don't include Movie/Video`。
2. **条目类型强制 `Type=Person`**：客户端按请求的 `IncludeItemTypes` 在
   客户端侧二次过滤响应条目——per-profile 的 `performer_item_type()`
   （非 Swiftfin 客户端返回 BoxSet）会被 HosPlayer 丢弃，返回 11 条仍
   显示为空。现固定返回 `Type=Person` + `PersonType=Actor`，与请求类型
   一致。同一查询回归验证：收藏影片（Movie+IsFavorite）不受影响。

### v7.3.10-CN.6 —— 收藏配置缺失警告 + 文档脱敏（自研）

1. **`FAVORITE_TAG` 未配置启动警告**（`config/bootstrap.py`）：收藏采用
   Stash 标签制（收藏 = 给场景/合集打 `FAVORITE_TAG` 指定的标签），但该键
   不在默认配置里——漏配时播放器收藏夹**永远为空**、点收藏静默不落库
   （表演者/工作室走原生 `favorite` 布尔，不受影响），且此前无任何提示。
   现在启动 banner 会给出 WARNING 与修复指引（含「全局键必须写在第一个
   `[player.*]` 分节之前」这一配置解析器的硬约束）。NAS 真机复现：
   SenPlayer 收藏夹空 + 代理日志 `Movie+IsFavorite: runtime.FAVORITE_TAG
   not configured - returning empty`。
2. **文档脱敏**：`MULTIFILE-AND-I18N.md` / `REFACTOR-PLAN.md` /
   `SCRAPING-NOTES.md` 中的内网 IP 与真实存储卷路径统一替换为
   `<NAS_IP>` / `/vol2/<DATA_VOL>` / `/vol1/<MEDIA_VOL>` 占位符。

### v7.3.10-CN.5 —— 工作室/厂商列表容器化修复（自研）

围绕「厂商列表点进去没有视频 / 有的有有的没有 / 要点两次才进去」的一批修复：

1. **空工作室过滤**（`endpoints/search.py`）：`/Studios` 此前没过滤
   `scene_count=0` 的工作室（Stash 会保留孤儿条目的空壳与子工作室），于是
   厂商列表里混进点进去永远为空的条目。现与 root-studios 栏、首页最新栏
   统一为 `studio_filter: {scene_count: {value: 0, modifier: GREATER_THAN}}`，
   NAS 实测 56 → 50，与 root-studios 栏数量一致。
2. **容器型 `/Items/{id}/Similar`**（`endpoints/items.py` + `endpoints/stubs.py`）：
   该端点原本是硬编码返回空数组的桩。实测 Yamby 打开工作室时**只**请求
   `详情 + Similar + 封面`、从不请求子项列表，工作室页的内容实际来自
   Similar —— 桩返回空即页面永远空白。现在 `studio-` / `performer-` /
   `group-` / `tagitem-` 会委派 `similar_items_for()` 返回该容器的场景
   （含分页与总量），`scene-N` 仍返回空、行为不变。
3. **`StudioIds` 作为容器定位**（`endpoints/items.py`）：SenPlayer 第一次点击
   厂商发的是 `Items?...&ParentId=root-studios&StudioIds=studio-N`（把工作室 id
   当过滤器挂在虚拟根上），而旧代码只在**没有** ParentId 时才读 StudioIds，
   于是第一次点击被丢弃 → 返回未过滤的厂商列表 → 表现为「要点两次才进
   视频列表」。现在 ParentId 为空或是虚拟根（`root-*`）时以 StudioIds 为
   权威容器定位；Roku 式「只用 StudioIds」的形状同时兼容。另把
   `replace("studio-", "")` 全部改为 `removeprefix`（旧写法会造出
   `studio-studio-N`，仅靠 replace 把两处前缀都吃掉才碰巧正确）。
4. **请求日志带 UA**（`middleware/logging.py`）：请求到达行改为
   `→ GET <path> [ua=...]`。多客户端（Yamby / SenPlayer / Infuse / Hills…）
   打同一批路径时日志无法归因，此前已两次误判客户端，故补上。

新增单测 `test_studios_empty_filter.py`（5 个）、
`test_similar_container_items.py`（7 个）、`test_studioid_parent_redirect.py`（8 个），
全量 304 通过；NAS 真机热补丁验证：第一次点击形状 `root-studios+StudioIds=studio-19`
返回 226 条（原 50）、50 个工作室双路比对 0 个不一致。

> 配置提示：Yamby 会把它不认识的 `Type=Studio` 详情页中的 Similar 渲染成
> 「推荐」栏；若要它按文件夹方式列出工作室作品，可在配置里单独给它设
> `[player.yamby] studio_type = Folder`（SenPlayer 保持 `Studio`）。

### v7.3.10-CN.4 —— Yamby 工作室导航修复（自研）

两处针对「Yamby 点工作室跳到集合 / 不显示场景」的修复：

1. **工作室条目类型**（758f3ef）：`Type=BoxSet` 的工作室会被 SenPlayer / Yamby
   路由进客户端的「集合」视图。新增 `studio_type` 每客户端配置
   （`players/profiles.py` + `mapping/image_policy.py::studio_item_type`），
   SenPlayer / Yamby 默认发 `Type=Studio`（语义正确），Infuse 等仍为
   `BoxSet + CollectionType=movies`。覆盖 `/Items/{id}`、root-studios、
   saved-filter 工作室行与视图内工作室栏。
2. **`GenreIds=studio-N` 导航**（本版）：开启 DEBUG 请求日志实测发现，Yamby
   点工作室时并不请求 `/Users/{u}/Items/studio-N`，而是发
   `GET /Users/{u}/Items?IncludeItemTypes=Movie,Series&GenreIds=studio-N&Recursive=true`
   ——把工作室 id 塞进 GenreIds 里。此前该形状被静默丢弃，工作室页拿不到
   该工作室的场景。现在 `_parse_filter_params` 识别 `studio-N` 形状并翻译成
   Stash 的 `studios INCLUDES` 过滤（`endpoints/items.py`），流派
   `genre-N` 形状不受影响。

新增单测 `tests/unit/test_genreids_studio_filter.py`（6 个）+ 
`test_studio_type_profiles.py`（5 个），全量 284 通过。

### v7.3.10-CN.3 —— 多文件版本名带上真实文件名（自研）

修复多文件（合并）场景在客户端版本选择器里的命名：此前版本名只有「分辨率 + 编码」
（如两行一模一样的 `1080p H264`），文件名完全丢失——合并场景的多个文件只要分辨率和
编码相同，用户就无法分辨哪行播的是哪个文件。

**修复后的命名规则**（`mapping/scene.py::multi_file_source_title`，
`format_jellyfin_item` 与 `endpoints/playback.py` 共用）：

| 文件情况 | 版本名 |
|---|---|
| 有文件名 + 有探测数据 | `second.mp4 (1080p H264)` |
| 有文件名、无探测数据 | `second.mp4` |
| 两者都缺 | `File <fileId>` |
| 同名冲突（不同目录同名文件） | 追加 `(#<fileId>)` 去重 |

要点：主文件的 MediaSource 名也换成文件名（仅 `MULTI_FILE_SCENES` 开启且场景含多个
文件时；单文件场景零变化）；客户端按 `Name` 区分版本行，跨源去重是硬要求。

**测试**：`tests/unit/test_scene_mapping.py` 新增 5 个测试，共 273 个单元测试通过。

详细说明见 [MULTIFILE-AND-I18N.md](MULTIFILE-AND-I18N.md) §2.8。

### v7.3.10-CN.2 —— 元数据刮削管线（自研）

为代理补上 Stash 的刮削能力桥接：Jellyfin 客户端（手机 App 的 Identify / 刷新元数据）→ 代理 → Stash 已装社区刮削器 + 已配置的 Stash Box → 结果写回 Stash。

**新增能力。**

- **三类入口**：按名搜索（`provider=all` 全扇出 / 指定社区刮削器 / 指定 Stash Box）、纯数字编号、URL 直刮。
- **数字编号多形态路由**：`SCRAPE_NUMERIC_URL_TEMPLATES` 支持一个刮削器多个 URL 形态（`|` 分隔）。默认 `fantiajp=…/posts/{id}|…/products/{id}`——Fantia 的帖子与商品是共用编号的不同对象，两边都返回 200，以前只合成 posts 形态导致数字查询刮出完全无关的结果。
- **相关性排序**：并发扇出从「先到者胜」改为「等待全部定向命中 → 按相关性排序 → 返回多结果（上限 3 组）」。相关性 = 候选 payload 与**条目自身文件名 / 标题**的 token 重叠数（camelCase 拆词，`LyaCutie` ↔ `Lya Cutie`），匹配形态置顶、其余保留但降级；同源 URL 去重（条目自身 URL 与同形态合成 URL 只显示一次）。
- **搜索词与排序词分离**：搜索用短净文本，排序用「标题 + 文件名」全文——`buena-320s.mp4` 的文件名才是区分 Fantia 同号双对象的唯一信号。
- **Stash Box 接入**：`source {stash_box_index}`；box 清单从 `configuration.general.stashBoxes` 发现并缓存；文件名自动归一化为演员查询；`SCRAPE_STASHBOX_ENABLED` 开关（UI 系统面板实时可改）。

**实测证据**（飞牛 NAS 真机）：Fantia `1006291` → 商品 `buena-320` 置顶（无关的帖子「青橙」降级第二，落库终态 `code=buena-320`）；`0541-LyaCutie-2160p` 识别 **0 → 10 条**结果（ThePornDB，performer 精确匹配）。267 项单元测试通过。

**限制**：StashDB / ThePornDB **不收录**小众站场景（如 Cospuri 编号场景），box 给出的是同演员其他站的候选，需人工挑选；精确刮削需自写站点刮削器且要求 NAS 有可达该站的出网路径。

完整排障记录见 [SCRAPING-NOTES.md](SCRAPING-NOTES.md)。

### v7.3.10-CN.1 —— 多文件（合并）场景 + 配置界面中英双语（自研）

**多文件（合并）场景。** 上游只下发合并场景的主文件——根因是 Stash 侧硬限制（流式路由硬编码 `scene.Files.Primary()`，无按文件取流的 API）。本分支的实现：

- `/PlaybackInfo` 为每个文件下发独立 `MediaSource`（复合 ID `scene-13-f751`），客户端天然出现版本选择器
- 非主文件由代理按 `LIBRARY_PATH_MAP` 翻译路径后**直读磁盘**（`FileResponse`，206 分片、拖进度条正常）；主文件仍走 Stash 原生流，零回归
- 默认关闭（`MULTI_FILE_SCENES` + `LIBRARY_PATH_MAP`）；开关关闭 / 映射为空 / 文件不可读均**静默回退**到原生流，不会因配错导致播放失败

**配置界面中英双语。** 8 标签页全部支持中英切换：gettext 风格「英文原串作键 + 运行时 DOM 走查」（zh-CN 目录 387 条），模板零标注；幂等重入、不与动态渲染抢节点；侧边栏切换（localStorage）与服务端 `UI_LANGUAGE` 两层优先级。**协议层零改动**，切换语言不影响客户端播放。

**一并修复**：`Content-Disposition` 携带中日文文件名时 HTTP 头（latin-1）编码崩溃成 500 空响应——按 RFC 6266 同时输出 ASCII 回退名与 `filename*=UTF-8''` 编码名。

客户端侧媒体库名汉化（场景/厂商/演员/分组/播放列表）同轮并入代码树，不再依赖单独挂载手改文件。

详细方案、部署形态与踩坑记录见 [MULTIFILE-AND-I18N.md](MULTIFILE-AND-I18N.md)。

### v7.3.10

@tanlidoushen 在 #28 上的第四次报告——我最初漏看并在未处理的情况下关闭了该 issue——Yamby 场景详情页头部中的视频流芯片（chip）渲染为空白，而音频芯片显示正常。

**根因。** `mapping/scene.format_jellyfin_item` 在为音频 `MediaStream` 构建时带了 `DisplayTitle`（例如 `"AAC - Stereo"`），但视频流完全没有 `DisplayTitle`。Jellyfin SDK 客户端从 `MediaStreams[].DisplayTitle` 渲染详情头部的流芯片，所以缺失的值会渲染为空白。而页面底部的媒体信息面板直接使用 `Width` / `Height` / `Codec`，这正是该面板不受影响的原因。

**修复。** 当已知宽高时，视频流现在按 Jellyfin 约定获得 `DisplayTitle` 与 `Title`，格式为 `{分辨率档位} {CODEC}`——`"4K H264"`、`"1080p HEVC"`、`"720p H264"`、`"SD MPEG4"`，或对不常见高度使用 `"{h}p {CODEC}"`。当尺寸未知时不编造标签（芯片保持空白，而非谎报媒体信息）。按报告者验证过的代码，按其建议应用。

**测试。** `tests/unit/test_scene_mapping.py` 中新增 5 个测试，覆盖每个分辨率档位及无尺寸的兜底情况。共 133 个测试通过。

### v7.3.9

关闭 #28——三个相关的标签/流派 bug，均由 @tanlidoushen 报告并定位根因，且本地修复已确认。

**Bug 1 —— `TAG_GROUPS` 文件夹对较短/常见的标签名（例如 `POV`）为空。** `endpoints/items.py`（两处）与 `endpoints/views.py` 中的标签查找使用了 Stash 的 `findTags(filter: {q: <name>})`，且默认 `per_page: 25`。当一个短标签名是许多更长标签的子串时（「Anal POV」、「Doggy POV」……中的 `POV`），精确匹配的标签可能被排到第一页之外。随后的 `.lower() == .lower()` 检查便失败 → 「未找到标签」→ 空文件夹。已在这三处调用点加上 `per_page: -1`，以匹配 `search.py`/`playlists.py` 中已有的模式。

**Bug 2 —— `GenreIds` 筛选被静默忽略（Yamby Android 应用）。** `endpoint_genres` 发出的流派条目带有 `Id: "genre-<stash-tag-id>"`。`endpoints/items.py` 中的 `_parse_filter_params` 读取了 `Genres` / `Tags` / `Years`（基于名称），但没有读取 `GenreIds`（基于 id），所以当 Yamby 在点击后将 id 回传时，该参数被静默丢弃，整个媒体库在未经筛选的情况下返回。现在：

- `endpoints/search.py` 维护一个模块级的 `_GENRE_ID_NAMES` 字典（`"genre-<id>" → 名称`），由 `endpoint_genres` 在每次 `/Genres` 响应时填充（包括父筛选和库级两个分支）。
- `_parse_filter_params` 读取 `GenreIds`，在字典中查找每个 id，并将解析出的名称追加到 `genres`——于是现有的标签名筛选路径接管。未解析的 id 静默丢弃（客户端预期在点击流派前调用 `/Genres`，每个 SDK 客户端都会这样做）。

**Bug 3 —— 场景详情页没有流派区块（Yamby 及其他 Jellyfin SDK 客户端）。** `mapping/scene.format_jellyfin_item` 中有两处缺口：

- `_SCENE_FIELDS` GraphQL 片段（在 `items.py` 中两处相同代码）获取了 `tags { name }` 但没有 `id`——即使映射代码想要，也没有可用于附加的 id。现在获取 `tags { name id }`——为对称也扩展到 `studio.tags` 与 `parent_studio.tags`（负载小幅增加，无害）。
- 条目字典发出了 `Genres: string[]`（遗留，Infuse/Swiftfin 使用）但从未发出 `GenreItems: NameGuidPair[]`（当前 Jellyfin SDK 用来渲染详情页流派行）。现在发出 `GenreItems`，其 `Id: "genre-<tag-id>"` 匹配 `endpoint_genres` 生成的形状，以便点击流派时能通过 Bug 2 的 `GenreIds` 解析器往返。

**中间件规范映射扩展。** 在 #27 的映射基础上新增了 `genreids`、`genres`、`tags`、`years`，使全小写的客户端（Roku 风格）命中相同的 `.get("GenreIds") / .get("Genres")` 读取。

**测试。** 新增 6 个：4 个在 `tests/unit/test_scene_mapping.py` 中用于 `GenreItems` 发出（形状、缺失 id 处理、空标签情况、顺序保持），2 个在 `tests/unit/test_middleware_paths.py` 中用于新的规范映射条目。总计 128 个测试通过。

### v7.3.8

关闭 #27——Roku 的制片商 / 演员磁贴为空，因为 Roku Jellyfin 频道发送**全小写的查询参数名**（`parentid=`、`startindex=`、`personids=`），而 `endpoints/items.py` 中的处理器只读取了混合大小写和 camelCase 拼写。由 @madlens95 报告并定位根因——包括确认的本地修复，以及建议在中间件中与已有的路径规范化一并规范化查询字符串的方案。

**比 v7.3.0 的路径修复低一层。** `CaseInsensitivePathMiddleware`（arsfeld 在 v7.3.0 为小写路径引入）只重写了 `scope["path"]`。`scope["query_string"]` 原样保留，所以 `/items/` → `/Items` 规范化正常，但查询中的 `parentid=studio-5` 仍保留其小写拼写，`.get("ParentId") or .get("parentId")` 落到 None。

**修复——在同一中间件中规范化查询字符串。** 新的 `_normalize_query_string` 辅助函数解析查询字符串，将每个参数名的小写形式与规范拼写映射（`{"parentid": "ParentId", "startindex": "StartIndex", …}`）匹配，命中时重写。未知参数原样通过；当查询已是规范形式时，恒等检查快速路径跳过解析+编码。代码库中每个现有的 `.get("ParentId") or .get("parentId")` 链现在对**所有**客户端大小写都生效——Infuse camelCase、Swiftfin PascalCase、Roku 小写——无需改动处理器。新的端点只需读取规范拼写，即可免费获得所有客户端支持。

受影响的参数（现在全部规范化）：`ParentId`、`StartIndex`、`Limit`、`Ids`、`PersonIds`、`SearchTerm`、`SortBy`、`SortOrder`、`SeasonId`、`EntryIds`、`Filters`、`Name`、`IncludeItemTypes`，以及（新增）`StudioIds`。

**另外（按报告者的附带观察）：** `endpoints/items.py` 现在处理裸 `StudioIds` 查询参数，将其映射到 `ParentId=studio-N`，使仅通过 `StudioIds` 筛选制片商的客户端（而非将制片商嵌进 `ParentId`）到达相同代码路径。逗号分隔值取第一个条目，以匹配现有 `studio-` 分支的单制片商语义。

**测试。** `tests/unit/test_middleware_paths.py` 中新增 14 个测试，覆盖既有的路径规范化（回归）与新的查询规范化：小写 → 规范、混合大小写 → 规范、规范为无操作、未知参数通过、空 QS 为无操作、值不被触碰、以及同请求中的端到端路径 + QS。

### v7.3.7

由一位在 iPad Brave 上测试 v7.3.6 的用户报告：新的复制按钮没有任何作用。在排查了许多误导性线索后，真正的 bug 其实是**静态资源缓存**——浏览器执行的是缓存中的 v7.3.6 之前版本的 `app.js`，根本没看到新的 `.pw-copy` 处理器。v7.3.6 的代码本身没问题。

**在每个版本发布时以及每次重启时都让静态资源缓存失效。**

- `index.html` 现在引用 `/static/app.js?v={{ASSET_V}}` 与 `/static/app.css?v={{ASSET_V}}`。模板替换注入 `<__version__>-<PROXY_START_TIME>`，所以任何版本变更或重启都会强制浏览器重新获取。iOS Safari（以及 iPad 上包装 WebKit 的 Chromium 浏览器——包括 Brave）对静态资源缓存非常激进，以至于硬刷新都不可靠地逐出；查询字符串变更才是可靠的修复。

**防御性的剪贴板改进**——在缓存角度清晰之前，基于报告 bug 的迭代而来。

- `copyText()` 现在检测 iOS/iPad（`navigator.platform` 上的 `/iP(hone|ad|od)/`，或以触摸能力「Mac」出现的设备——iPad 在桌面站点模式下的自我报告方式）并直接走 iOS 友好路径：`<textarea readonly>` + `focus` + `select` + `setSelectionRange(0, len)` + `document.execCommand("copy")`。`.select()` 之后的 `setSelectionRange` 是 iOS Safari 需要的特定步骤。
- 新的 `copyLazy(getText, msg)` 辅助函数用于异步获取值的情况（连接标签页上的掩码字段揭示）。在非 iOS Chromium 上使用 `ClipboardItem({"text/plain": Promise<Blob>})` + `navigator.clipboard.write`——跨 `await` 保留瞬时用户激活的正确模式。在 `writeText` 之前 await 会在 Chrome/Brave/Edge 中丢弃用户手势，并以 `NotAllowedError` 被拒绝。
- 复制按钮在点击时闪烁 `✓` 700 毫秒，所以即使剪贴板操作本身失败，移动用户也能立即获得点击已被接收的视觉反馈。
- `copyText` 的 `execCommand` 兜底现在正确地将 `false` 返回视为失败（之前在复制实际未发生时静默提示「成功」）。

### v7.3.6

连接（Connection）标签页上的小型体验增强：在你会在设置期间输入到兼容 Jellyfin 的播放器的四个字段旁边加了复制按钮（⧉）——**API 密钥、公共 URL、用户名、密码**。与仪表盘上的「连接播放器」模态框（它过去是、现在仍是一次抓取全部三者的最快方式）思路与辅助函数相同，但适用于那些先落在连接标签页、又不想在触摸设备上从 `<input>` 中选择并复制的人。

掩码字段（密码、API 密钥）在复制前通过现有的 `/api/config/reveal` 端点获取真实值，所以剪贴板携带的是真实密钥，而非星号或空白。复用了 v7.2.0 引入的 `.pw-wrap` / `.pw-reveal` 样式与 `copyText()` 剪贴板辅助函数。

### v7.3.5

关闭 #26（@stashcollection14）——Stash 每场景的「总播放时长」列一直为零，因为代理从未在 `sceneSaveActivity` 上发送 `playDuration` 参数。播放次数和进度更新正确（在 v7.3.4 修复）；时长没有。

**根因。** Stash 的 `sceneSaveActivity(id, resume_time, playDuration)` 变更将 `playDuration` 参数*累加*进场景的总时长中。我们在 `endpoints/views.py` 中的三处调用点（进度、停止 >90%、停止 ≤90%）只传了 `resume_time`，所以 play_duration 从未被触碰。

**修复。** 现在三处调用点都发送 `playDuration = 自该串流上一次事件以来的挂钟秒数`。该增量来自一个小辅助函数（`_consume_watched_delta`），它从被追踪的 `_active_streams` 记录读取 `last_progress_time`，更新它，并返回上限为每次事件 60 秒的增量。使用挂钟时间（而非位置增量）意味着该计数不受拖动影响，并在行为良好的客户端上自然正确地处理暂停（它们在暂停时停止触发 Progress 事件，所以不计时间）。每次事件 60 秒的上限防御了客户端长时间停滞或延迟的 Progress 事件，否则会夸大计数。

每个事件的日志行现在包含所加的增量，便于在日志中抽查：

```
⏸ Saved resume + recorded play: scene-3814 at 1570s (21%, +14s duration)
▶ Auto-marked played: scene-3814 (100% watched, +8s duration)
```

### v7.3.4

关闭 #25 第二部分——部分播放的会话未被记录到 Stash 的 `play_history` 中。报告者 @tanlidoushen 观看了 Hills Lite 的一个场景到 21%，退出，并期望该场景出现在 `?sortby=last_played_at&sortdir=desc` 的顶部。续播位置被正确地保存了，但 `play_count` 从未递增，也没有写入 play_history 条目——所以 Stash 不知道发生了一次播放。

**根因。** `endpoints/views.py` 在 `Sessions/Playing/Stopped` 上仅当用户观看 >90% 时才调用 `sceneAddPlay`。低于此值的都被当作纯粹的「进行中」——保存续播位置，不记录播放。在此策略下，观看半个场景后退出的用户在 Stash 历史中没有任何该会话的证据。

**修复。** 任何停止位置超过 30 秒阈值的会话现在都通过 `sceneAddPlay` 记录一次播放（它递增 `play_count`、添加 `play_history` 条目并推进 `last_played_at`）。低于 30 秒的会话仍只保存续播位置——30 秒是「短暂点按」阈值，低于它我们假设是意外点击或漂移的拖动，而非真实观看。现有的 >90% 自动标记行为不变（仍记录播放并清除续播位置）。

**需注意的行为变更。** 每个现有的 Infuse / Swiftfin / SenPlayer / Roku 用户都会开始在 Stash 播放历史中看到部分观看会话，并反映在 `last_played_at` 中。这与 Stash 自带的 Web UI、Plex、Trakt 及大多数媒体系统追踪「你看过这个」的方式一致——但如果你之前依赖「只有完整观看才算数」，这个版本会改变它。

### v7.3.3

#25 中三个问题里的两个（由 @tanlidoushen 报告）。第三个——Hills Lite 的「继续观看」——仍在等待报告者提供日志片段调查中。

**GraphQL 别名提示不再作为警告记录**（#25 问题 1a）

- Stash GraphQL 响应中的 `errors` 数组混合了真实错误与信息性提示——例如当配置名通过 Stash 别名而非主名解析时（`"name 'SERIES' is used as alias for '系列'"`）。代理曾将整个数组以 `WARNING` 记录，所以使用非英文主标签名的用户每次查找都会看到虚假的噪音。匹配 `is used as alias for` 的提示现在以 `DEBUG` 记录；真实错误仍以 `WARNING` 记录。

**生成媒体库封面上 CJK 字形**（#25 问题 1b）

- 标签组虚拟媒体库封面生成器（`util/images.py`）使用带 DejaVu Sans Bold 的 PIL，其缺少 CJK 字形——中文/日文/韩文标签名在封面上渲染为豆腐块（`[ ] [ ]`）。在标签包含 CJK / 半角全角范围内任何字符（码点 ≥ 0x2E80）时，新增了优先使用的 CJK 可用字体路径列表。纯拉丁标签继续使用 DejaVu，所以现有封面在视觉上不变。
- **Dockerfile：** 新增 `fonts-noto-cjk`，使 Noto Sans CJK Bold TTC 在容器内可用。原生（非 Docker）安装需要自行安装 CJK 字体；选择器会在标准系统路径自动找到 Noto CJK、PingFang 或 Hiragino Sans GB。

### v7.3.2

修复问题 #24——Windows 原生运行时的 `UnicodeDecodeError`（Docker 用户从未受影响）。由 @stashcollection14 报告，并给出确切的单行修复。

**根因**

- Python 的 `Path.read_text()` 与 `open(path, 'r')` 在未提供编码时使用平台的首选编码。在 Linux/macOS 上是 UTF-8；在 Windows 上是 `cp1252`，其无法解码 v7.2.0 仪表盘模板为「连接播放器」密码揭示引入的眼球 emoji（👁 / 🙈）。代理在 Windows 模块导入时崩溃，报错 `'charmap' codec can't decode byte 0x81`。

**修复**

- 在生成代码中每次文本模式文件打开/读取/写入都加上 `encoding='utf-8'`：仪表盘模板（被报告的代码点）、配置文件读写（加载器、写入器、辅助函数、迁移、v7.3.1 的 heal-append、仪表盘配置保存器、封禁 IP 写入器）、日志尾读取器、统计 JSON、认证调试转储。同样的潜在 bug 存在于 16 处；报告者恰好命中了导入时崩溃的那一处。任何读取或写入用户内容文本的地方现在都显式按 UTF-8 解码/编码，与平台无关。
- 回归测试：`tests/unit/test_encoding.py` 锁住 `index.html` 包含 `cp1252` 无法解码的字节，所以从 `ui/api.py` 移除显式 `encoding='utf-8'` 会在 Windows 上重新引入崩溃并使 CI 失败。

### v7.3.1

关闭 v7.3.0 的一个缺口：现有的 v2 安装升级到 v7.3.0 时不会在其配置或播放器标签页中看到新的 `[player.roku]` 配置档，因为 `V2_DEFAULT_PLAYERS` 仅在那些安装已经运行过的一次性 v1→v2 迁移期间被查询。任何后续添加默认配置档的发布对它们都是不可见的。

- **缺失默认播放器配置档的启动修复。** 在 schema 迁移短路（配置已为 `CONFIG_VERSION = 2`）之后，检查 `V2_DEFAULT_PLAYERS` 中用户配置缺少的任何区段并追加它们。幂等、仅追加——绝不修改或移除现有区段，所以手动自定义的 `[player.roku]` 原样保留。当配置只读时为无操作（记录问题并继续）。将 `V2_DEFAULT_PLAYERS` 视为一个鲜活的「每个安装都应拥有」列表，而非冻结的 v1→v2 快照。

### v7.3.0

Roku Jellyfin 应用支持，加上一个影响任何发送全小写 URL 的客户端的路径匹配 bug。全部四个提交由 @arsfeld 创作，从其 fork 拉入。

**Roku 支持**

- 新的 `[player.roku]` 配置档（横版海报、BoxSet 演员类型）——仅在全新安装 / v1→v2 迁移时添加；现有的 v2 安装需要通过播放器标签页添加它。
- Roku 应用探测的四个新端点桩，仅 iOS 客户端不探测：`/System/Configuration/Encoding`（声明仅直接播放、无转码）、`/Items/{id}/Images/Logo[/{index}]`（静默 404——Stash 没有 logo 概念）、`/Items/{id}/Images`（声明 Primary + Backdrop；空列表会在详情屏使 Roku 应用崩溃）、以及显式的 `/Items/Suggestions` 路由（之前匹配 `/Items/{item_id}`，`item_id="Suggestions"` 并作为数字 id 被发往 Stash GraphQL）。

**路径规范化（影响所有客户端）**

- `CaseInsensitivePathMiddleware` 之前仅在请求路径与其小写形式不同时才运行模板匹配，所以任何发送全小写路径（`/items/scene-11/images`）的客户端静默绕过了静态映射和模板匹配器，落到 `catch_all`。Roku 这样做；其他客户端也可能。现在在静态映射未命中时总是运行模板匹配。
- 尾部斜杠兜底：`/items/?…` 现在匹配注册的 `/Items` 路由。显式以尾部斜杠注册的路由（`/Playlists/`）仍通过首次查找解析，所以兜底不会遮蔽它们。

**播放诊断**

- `PlaybackInfo` 入口、`PlaybackInfo` 响应（含封装格式/编解码器/分辨率/码率/时长/字幕数）、以及串流端点入口从 DEBUG 提升到 INFO。生产 INFO 日志现在显示每次播放尝试的三行追踪，而非客户端导航与现有 `▶ Stream started` 标记之间的静默间隙。有助于诊断 Roku/Streamyfin 直接播放 vs 转码的失败。

### v7.2.0

仪表盘上新的「连接播放器」界面与可配置的公共地址，使播放器所需的凭据和服务器 URL 在一处可见，而非分散在配置中。

**连接播放器**

- 仪表盘头部按钮打开「连接播放器」模态框，显示服务器地址、用户名与密码，每个都带复制按钮。密码以眼球揭示开关掩码，并在模态框关闭时重新掩码。作为偶用弹窗而非常驻仪表盘卡片展示。

**公共 URL**

- 新的 `PUBLIC_URL` 配置键（连接 → 公共地址，实时——无需重启）用于外部可达的 Jellyfin API 地址。代理无法自动检测此地址——它自己的 IP 是内部 Docker 地址，且在 SWAG 等反向代理之后，公共主机/协议/端口存在于代理上——所以连接卡片仅在设置了 `PUBLIC_URL` 后才显示服务器地址，否则显示提示。没有误导性的自动猜测地址。

**密钥揭示**

- 连接标签页上的 API 密钥与客户端密码字段获得眼球揭示。由于表单将密钥输入留空以使「留空 = 不变」在保存时成立，揭示会惰性地从新的白名单 `GET /api/config/reveal` 端点获取真实值，隐藏时再次清除——输入新值则保留编辑。

**修复**

- 下载配置现在在反向代理后可用：将顶层 `window.location` 导航（SWAG 可拦截并丢弃同源上下文）替换为带凭据的 `fetch` → Blob 下载，从 `Content-Disposition` 解析文件名。

### v7.1.7

问题 #16（SERVER_ID 轮换）+ 问题 #17（Infuse 中的收藏）——打包在一起，因为 #17 的根因被证明与 #16 同属配置写入器的 bug 家族。

**收藏**

- `FAVORITE_TAG` 的大小写不敏感比较。配置 `FAVORITE_TAG=FAVORITE` 对应现有名为 `Favorite` 的 Stash 标签，曾静默破坏 `IsFavorite` 读取——代理正确应用了标签（Stash 的标签查找大小写不敏感）但在读取时返回 False，所以 Infuse 从未反映回收藏，也从未发送移除。
- 当 Stash 写入失败（例如标签无法创建）时，切换处理器不再声称成功；响应现在反映实际的前置状态。

**配置写入器**

- 仪表盘保存全新键现在插入到全局作用域（在第一个 `[section]` 头部之前，任何 `# ==== ... ====` 分隔线之上）。之前新键分支追加到文件末尾，加载器将那里的 `KEY = VALUE` 绑定到尾部区段的字典——所以刚设置的 `FAVORITE_TAG` 最终变成 `cfg_sections["player.default"]["FAVORITE_TAG"]`，在运行时不可见。插入逻辑通过 `find_global_insert_idx` 辅助函数在 `save_config_value`（单键写入）与仪表盘处理器（批量写入）间共享。
- 读取时修复预扫描：当仪表盘处理器读取配置时，它会剥离任何位于 `[section]` 块内、属于已知全局键的行，并记录 `Hoisting misplaced global key out of [...]: <KEY>`。下一次保存会重新插入到全局作用域，所以现有文件自愈。
- 注释去重，使 `CONFIG_LAST_BOOT_AT` 的每次启动重写不会累积同一注释行的副本。
- 写入前折叠空行漂移（每次重启多一个空行）。

**配置持久化诊断**

- `SERVER_ID` 与 `ACCESS_TOKEN` 在首次生成时持久化（在 v7.0.0 中每次启动都重新生成，破坏了客户端重连——问题 #16）。
- 跨重启持久化检测器：引导时每次启动写入 `CONFIG_LAST_BOOT_AT` 和一次性的 `CONFIG_PERSISTENCE_INTRODUCED` 标记。结合是否加载了 `SERVER_ID`，将文件分类为 `persisted` / `not_persistent` / `not_writable` / `unverified` 并在仪表盘展示。捕获匿名卷 / tmpfs / 缺失 `/config` 挂载等从用户侧看像保存 bug 的情况。之前的 `os.access + open(r+)` 可写性探测被保存并回读往返取代。
- 仪表盘新增 `not_writable`（现有）与 `not_persistent`（新）横幅，各指向可能的原因。

**版本报告**

- `stash_jellyfin_proxy/__init__.py` 中的单一 `__version__` 常量。仪表盘 `/api/status`、启动日志横幅与 HTML 品牌徽章都读取它；之前三个独立硬编码字符串在各版本间漂移（仪表盘停在 v7.0.0，启动横幅停在 v7.1.1）。

### v7.1.0

**播放列表**

- 新的 `Playlists` 库，由可配置父标签（`PLAYLIST_PARENT_TAG`，默认 `Playlists`）支撑。该标签的每个直接子标签就是一份播放列表；携带该子标签的场景即为其条目。
- 完整的 Jellyfin `PlaylistsController` 表面：创建、重命名、添加/移除条目、删除、列出用户——每个变更都有保护，使得只有配置父标签的直接子标签可被触碰。
- 按客户端渲染：Infuse 与 Jellyfin Web 客户端用原生 `Playlist` 类型（完整的创建/编辑/删除 UI）；Swiftfin 与 SenPlayer 用 `BoxSet` 形状（它们的 UI 缺少原生 Playlist 渲染器——可浏览和播放但无法管理）。配置档标志 `playlist_native` 在需要时按客户端覆盖。
- 播放列表磁贴渲染为场景截图合成，播放列表名作为标签叠加（与 TAG_GROUPS 外观相同）。
- 播放列表父标签及其子标签从通用标签列表、搜索提示与每场景的标签 / 流派中自动隐藏，使标记标签不渗入 UI 的其余部分。

### v7.0.0

该项目历史上最大的发布——多月的重构（阶段 0 → 5B）加上一波发布后的打磨。

**架构与打包**

- **现在是一个正规的 Python 包**。用 `python -m stash_jellyfin_proxy` 或 `stash-jellyfin-proxy` 控制台脚本运行。顶层的 `stash_jellyfin_proxy.py` 启动器已移除——Dockerfile、compose 与 CI 都调用该包。**对已自行固定 Docker `CMD` 的用户是破坏性变更**；已发布的镜像不受影响。
- **全程异步 httpx**——`requests` 不再是依赖。串流是真正的字节区间透传，使用 `aiter_bytes()`。
- 模块布局拆分为 `endpoints/`、`mapping/`、`middleware/`、`players/`、`stash/`、`state/`、`ui/`、`util/`、`config/`、`cache/`。唯一事实来源在 `runtime.py`。
- 纯 ASGI 请求日志中间件，使串流不被包裹。
- v1 → v2 配置迁移在启动时运行一次，并在 Web UI 中以横幅提示变更摘要。
- TTLCache 实时追踪 Stash 连接性，而非每次请求轮询。
- 全局错误契约（`StashUnavailable` / `StashError` / `BadRequest`）带一致的 JSON 形状。
- 特性描述测试工具 + 92 个单元测试。

**剧集支持（阶段 2）**

- 带有 `SERIES_TAG` 的制片商被视为电视剧。它们的场景在各处成为单集——列表、详情、图片、搜索。
- 按客户端的 `series_collection_type`：Swiftfin → `tvshows`（通过 `/Shows/{id}/Seasons` + `/Shows/{id}/Episodes` 的原生「剧集 → 季 → 单集」导航）；其他客户端 → `movies`（扁平 BoxSet）。
- 通过 `SERIES_EPISODE_PATTERNS` 的单集标题解析链，在 Web UI 中带 regex 测试器。
- 制片商/剧集详情页获得完整的 About 元数据；季磁贴渲染横版；单集海报强制横版。
- 自动创建标签大小写不敏感（配置 `Series` 匹配现有 `series`）。

**播放器配置档（阶段 2）**

- 按客户端行为由 `[player.*]` 配置区段驱动——UA 子串匹配、首胜、默认兜底。
- 配置档控制 `performer_item_type`、`scene_poster_format`、`series_collection_type`。
- 独特 UA 捕获到 `ua_log.json` 并在 Web UI 中展示，支持一键创建配置档。

**图片（阶段 3）**

- 感知宽高比的图像接口，带有真实竖版裁切和可配置锚点（`POSTER_CROP_ANCHOR`）。
- 在 SERIES 兜底链中，制片商 Logo 优先于场景截图。
- 媒体库磁贴重新设计：场景截图背景 + 50% 变暗 + 标签叠加，应用于媒体库根与 TAG_GROUPS。
- 按进程重启的 `ImageTag` 轮换破除原生客户端图片缓存。

**流派与筛选面板（阶段 3 §7.1，阶段 4 §8.5）**

- `GENRE_MODE`：`all_tags` / `parent_tag` / `top_n` 带 `GENRE_PARENT_TAG` / `GENRE_TOP_N`。
- Swiftfin 筛选抽屉：年份、流派、标签、已喜欢、已播放——在 `/Items` 路径与搜索中全程遵守。
- AND/OR 流派逻辑；感知层级的标签筛选（深度：-1）。
- 流派 + 标签在显示与每场景中按字母排序。

**首页 / 焦点图（阶段 4 §8.2，§8.4）**

- `HERO_SOURCE` 可在 `recent` / `random` / `favorites` / `top_rated` / `recently_watched` 间配置，带 `HERO_MIN_RATING`。
- 各媒体库默认排序（`SCENES_DEFAULT_SORT`、`STUDIOS_DEFAULT_SORT` 等）用于未指定 SortBy 的客户端。
- 阶段 4 §8 首页标签页 + 筛选面板 + 排序默认值 + 媒体库美术定稿。

**元数据（阶段 3 §7.2）**

- 排序冠词剥离（`SORT_STRIP_ARTICLES`）使「The X」排在 X 下。
- `OFFICIAL_RATING` 作为配置键暴露（默认 `NC-17`）。
- 场景元数据：完整 About 面板内容、标签行、详情页上的父制片商数据。

**Web UI（阶段 5A + 5B）**

- 8 标签页侧边栏导航取代单页 UI：仪表盘、连接、媒体库、播放器、播放、搜索、系统、日志。
- 实时测试连接探针、带实时 UA 反馈的按客户端播放器配置档编辑器、客户端侧剧集-单集 regex 测试器。
- 实时仪表盘带活动串流 + 最热播场景 + 持久化累计统计。
- HTML/CSS/JS 提取到模板 + `/static/app.css` + `/static/app.js`。
- 保存行为徽章带一致的符号与悬停提示。
- 日志标签页带筛选、下载与复制按钮。

**发布后打磨**

- 媒体库根 `ImageTag` 轮换扩展到 TAG_GROUPS 磁贴。
- Swiftfin：筛选参数在搜索 + 全局 `/Items` 路径中遵守；制片商 + 合集页上的 rail 探测泄漏修复；CollectionType + LATEST_GROUPS 启动崩溃修复；`/Shows` 端点接线；演员页不再显示 7 个空白类别 rail。
- SenPlayer：收藏切换响应现在为完整 `UserItemDataDto`；横幅通过 `BANNER_MODE` / `BANNER_POOL_SIZE` / `BANNER_TAGS` 显示随机场景。
- Findroid / iPad 客户端：缺失端点桩化；所有 BoxSet 文件夹项设置 ImageBlurHashes。
- 停止将 `/` 重定向到 `/System/Info/Public`——官方 Jellyfin 应用的启动探针依赖 `/`。
- 剧集根磁贴不再渲染空白（缺失 `MENU_ICONS` 条目）。
- `/Items//` 双斜杠警告加固。

### v6.02

- **SenPlayer 首页横幅**：SenPlayer 的轮播横幅现在由带截图的随机场景驱动——两种模式，`recent` 与 `tag`，通过 Web UI 暴露。
- **按场景唯一的 `ImageTag` 与 `Etag`**：每个场景有独特的 `ImageTags.Primary`（`p<id>`）与 `BackdropImageTags`（`b<id>`）；`Etag` 派生自播放状态，使客户端在状态变化时重新获取。
- **收藏切换修复**：`POST` / `DELETE` 在 `/Users/{userId}/FavoriteItems/{id}`（及 `UserFavoriteItems` 别名）返回完整 `UserItemDataDto`，使客户端 UI 无需导航往返即对账。
- **DateLastContentAdded 排序**：SenPlayer 对制片商 / 演员 / 合集的默认排序键现在映射到 `created_at`。

### v6.01

- **合集收藏**通过用于场景的相同 `FAVORITE_TAG` 标签切换方法（`movieUpdate` 变更 + 每个合集查询中的 `tags { name }`）。

### v6.00

- 多客户端支持（Infuse、SenPlayer 完全；Swiftfin 及其他部分——在 v7.0.0 完全收尾）。
- 完整的 Swiftfin 兼容走查：`/UserFavoriteItems/` 别名、每个 BoxSet 项上的 `ImageBlurHashes`。
- 播放 / 续播 / 已看同步——`play_count`、`resume_time`、`last_played_at` 与 Stash 往返。>90% 已看 = 自动已看 + 清除续播。
- 场景基于标签的收藏（取代损坏的 `organized` 方法）、演员原生字段、制片商 `studioUpdate`。
- `RunTimeTicks` 始终存在于 `MediaSources` 中；停止处理器在客户端发 0 时从 Stash 解析时长。
- Android 客户端支持：大小写不敏感路径中间件；`/ClientLog/Document` 桩。
- 丰富的 `MediaStreams` 元数据（编解码器、分辨率、码率、帧率、声道布局）。

### v5.04

- 跨演员 / 制片商 / 合集 / 标签 / 已保存筛选器的排序支持。
- 移除流派/标签上限。

### v5.03

- 此前加载失败的场景的部分日期 ISO-8601 修复。
- 无图片的演员将其 `PrimaryImageTag` 设为 null。

### v5.02

- 丰富的 `MediaStreams` 元数据。
- 字幕下发（SRT / VTT）。
- 已保存筛选器浏览。
- 演员 / 制片商 / 合集图片服务。
- 基于标签的媒体库文件夹。

### v5.00

- 初始发布：Jellyfin API 模拟、Stash GraphQL 集成、Web UI、Docker。
