# Hakuya's LoRA Manager

在 ComfyUI 里找 LoRA、下载 LoRA、整理本地 LoRA，再把多个 LoRA 叠到同一个节点上。

只要 ComfyUI 原生支持的底模都能用，包括 SD 1.5、SDXL、Pony、Illustrious、Flux、Qwen、Krea、MOSS、Wan 和 Anima。

## 安装

在 `ComfyUI/custom_nodes` 目录下执行：

```bash
git clone https://github.com/AmamiyaHakuya/Hakuyas-LoRA-Manager.git
```

也可以下载 ZIP 解压到这个目录。装好后重启 ComfyUI，不需要额外安装依赖。

## 上手

1. 在工作流里搜索并添加「多 LoRA 加载器」。
2. 接上模型。LoRA 带文本编码器权重的话，把 CLIP 也接上。
3. 点节点上的按钮打开管理器，挑好 LoRA 应用到节点。
4. 回到节点上调强度，然后照常运行。

## 管理器里有什么

### 本地 LoRA

ComfyUI 登记过的 `loras` 目录都会出现在这里，可以按名字、底模和文件夹查找。

- 在左侧新建文件夹，输入 `SDXL/角色` 这样的路径可以一次建好几层。文件夹能改名，空文件夹能删除。
- 把卡片拖到左侧文件夹就能归档。勾选或按住 Ctrl 点选多张，可以一起移动。
- 把一个文件夹拖到另一个文件夹上，会连同里面的内容一起挪过去。
- 在这里移动文件后，当前工作流节点里引用的路径会跟着更新。
- 「一键匹配所有哈希值」会按文件哈希去 Civitai 补全信息和预览图，中途可以停下。也可以只匹配单个 LoRA。
- 详情里能打开文件所在位置，或者删除这个 LoRA。

扫描结果会存一份快照。重启 ComfyUI 后再打开，先显示上次的列表，再在后台刷新。

### 发现

直接在 Civitai 上搜 LoRA，可以限定底模、分类和标签，并按评分、下载量或发布时间排序。

选好版本后点「下载并应用」，下载完成会自动加到节点上。保存位置默认按底模和 Civitai 分类归档，也可以自己指定文件夹。本地已经有的 LoRA 会被标出来。

### 收藏夹

本地 LoRA 和还没下载的在线 LoRA 都能收藏，并放进自建的收藏分类。

### 已应用

这里列出当前节点上的全部 LoRA，按从上到下的顺序生效。拖动或用方向键调整顺序，可以一键全部启用或停用。误删的条目能马上撤销，文件已经不在的条目会标成缺失。

### 下载任务

查看下载进度和剩余时间。进行中的任务可以取消，失败的任务会说明原因，并能直接重试。

## 节点面板

每个 LoRA 在节点上占一行，带开关、强度滑条和移除按钮。点 LoRA 名字复制触发词，双击滑条恢复到 1.00。

运行时会跳过找不到文件的 LoRA。LoRA 和当前底模对不上时，控制台会给出提示。

### Anima 2.9B 适配

把 28 层的 Anima 2B LoRA 用在 40 层的 Anima 2.9B 上时，节点会把权重对到 2.9B 继承下来的层。其他底模不受这个选项影响。

| 选项 | 效果 |
| --- | --- |
| `auto_29b_propagate_50` | 默认。继承层保持原强度，新增的 12 层按 50% 强度补上 |
| `auto_29b_inherited_28` | 只作用于继承的 28 层 |
| `auto_29b_propagate_100` | 新增层也用满强度，风格更重 |
| `native_no_remap` | 不做适配 |

## 配置

配置文件在 `ComfyUI/user/anima_tools_lora_manager/config.json`。没有这个文件就新建一个，改完重启 ComfyUI。

```json
{
  "civitai_api_key": "",
  "allow_nsfw": false,
  "save_metadata": true,
  "save_preview": true
}
```

`civitai_api_key` 用于需要登录才能下载的资源。`allow_nsfw` 控制是否显示受限内容。后两项决定下载时要不要顺带保存元数据和预览图。

收藏和本地库快照也放在同一个目录，更新插件不会清掉。

## 附带的提示词节点

插件里还有一组按 Anima 写法整理标签的提示词工具，放在 `AnimaArt` 分类下。

- **Anima 提示词** 和 **Anima 提示词+**：把提示词拆成几个输入框来写，每个框都能打开图库挑画师、角色、服装、姿势和背景，也能让其中某几类每次运行随机换。带 + 的版本会直接输出编码后的条件。
- **单类选择器**：画师、角色、服装、背景、姿势各一个节点，可以前后串联。
- **Anima 提示词随机抽卡器**：按种子随机组合一整段提示词，角色和服装可以分别锁定。
- **Anima Danbooru Random Image**：按给定标签从 Danbooru 随机取一张图，并输出整理过的标签，位于 `Anima/Danbooru` 分类。

图库里收录了千藤的衣柜、渡鸦的构图鉴和凉夏之夜的构图风格三套社区标签，也可以在「我的Tag」里存自己的常用标签。

## 数据来源

- 角色数据：[AnimaDex](https://github.com/zetaneko/AnimaDex)
- 画师数据与样图：[Anima Style Gallery](https://anima.mooshieblob.com/)
- 社区标签：叫我千藤就好了、渡鸦、凉夏之夜，整理自 [quicktagcloud](https://novelai.quicktagcloud.com/)
- 服装标签组：[Danbooru](https://danbooru.donmai.us/wiki_pages/tag_group%3Aattire)
