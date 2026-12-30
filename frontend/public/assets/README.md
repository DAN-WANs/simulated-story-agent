# 角色 / 背景素材约定与清单

组件通过 `src/assets/characterAssets.js` 中的 manifest 按**约定路径**引用素材：

- 角色立绘 / 头像：`/assets/characters/<key>.png`
- 页面背景：`/assets/backgrounds/<key>.png`

加载顺序：**约定 PNG（透明）→ 现有 JPG 回退 → 占位**。
把透明 PNG 按下面的路径放入即可自动生效，无需改组件代码。

## 一、现有素材（来自 `Desktop\素材`，均为 JPG，非透明）

| 约定 PNG 路径（待补） | 现有 JPG 回退 | 原始文件 | 用途 |
| --- | --- | --- | --- |
| `characters/shadow-standee.png` | `characters/shadow-standee.jpg` | `暗影大人2.JPG` | 暗影立绘（登录左栏、空状态、页面背景） |
| `characters/shadow-avatar.png` | `characters/shadow-avatar.jpg` | `暗影大人帅脸.JPG` | 暗影圆形头像 |
| `characters/sid-standee.png` | `characters/sid-standee.jpg` | `暗影大人路人时候侧脸.JPG` | 路人席德立绘（路人模式） |
| `characters/sid-avatar.png` | `characters/sid-avatar.jpg` | `暗影大人路人时候帅脸.JPG` | 路人席德圆形头像 |
| `backgrounds/shadow-key-visual.png` | `backgrounds/shadow-key-visual.jpg` | `暗影大人.JPG` | 登录页主视觉背景 |

## 二、缺图清单（透明 PNG 缺失）

| 状态 | 约定路径 | 说明 |
| --- | --- | --- |
| 仅有 JPG 回退 | `characters/shadow-standee.png` | 缺透明底，当前以低透明度柔光剪影呈现 |
| 仅有 JPG 回退 | `characters/shadow-avatar.png` | 缺透明底，头像为圆形裁切 JPG |
| 仅有 JPG 回退 | `characters/sid-standee.png` | 缺透明底，路人模式以暖色剪影呈现 |
| 仅有 JPG 回退 | `characters/sid-avatar.png` | 缺透明底，头像为圆形裁切 JPG |
| 仅有 JPG 回退 | `backgrounds/shadow-key-visual.png` | 缺透明底，当前以 screen 低透明度叠加 |
| 完全缺失（显示占位） | `backgrounds/shadow-garden.png` | 暗影庭园据点场景背景 |
| 完全缺失（显示占位） | `backgrounds/midgar-academy.png` | 米德加魔剑士学园场景背景 |

> 占位说明：缺图时 `CharacterAvatar` 显示「影 / 席」字形魔力球，`CharacterStandee` / `PageBackdrop` 显示低透明度圆形光晕占位，不影响文字可读性。
> 混合模式：透明 PNG 使用 `screen` / `lighten`；现有 JPG 带实色底，深色主题下自动降亮度并以 `normal` 柔光剪影融入，浅色路人模式不压暗。
