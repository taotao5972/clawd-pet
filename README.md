# Clawd 桌宠 🦀

一只在桌面上瞎跑的像素小螃蟹。透明背景、到处溜达、自动切换动作,偶尔冒头跟你说句话(接任意 OpenAI 兼容 API,带自定义人设和记忆)。macOS 玻璃风右键菜单。

## 快速开始

```bash
git clone <your-repo-url>
cd clawd-pet
python3 -m venv .venv
.venv/bin/pip install PyQt6 pillow
.venv/bin/python clawd_pet.py
```

不配置任何东西也能跑:会说内置台词,不联网。

## 让它真的会说话

```bash
cp config.example.json config.json
cp memory.example.md memory.md
```

然后编辑 `config.json`:

| 字段 | 说明 |
|---|---|
| `api.base_url` | OpenAI 兼容接口地址,如 `https://api.openai.com/v1` 或你的中转 |
| `api.api_key` | 你的 key(留空则只说内置台词) |
| `api.model` | 模型名 |
| `persona` | 它的人设与说话风格,留空用内置默认 |
| `pet.speak_min/max_minutes` | 自动冒头说话的间隔范围(分钟) |
| `pet.size` | 大小,右键菜单也能改 |

`memory.md` 里写你想让它知道的事,说话时会参考。`config.json` 和 `memory.md` 都在 `.gitignore` 里,不会被提交。

## 操作

- **左键拖拽**:搬它去任何地方
- **双击**:立刻说句话
- **右键**:菜单(说话 / 24 种动作 / 溜达开关 / 大小 / 退出)

## 踩坑记录(macOS + PyQt6 透明窗口)

给想自己写桌宠的人:

1. **别用 QMovie 播透明 GIF** —— `setScaledSize` 会丢透明通道,且不管 Retina,又白又糊。用 Pillow 逐帧解码,按 `devicePixelRatio` 缩放后 `setDevicePixelRatio`。
2. **别用 `app.setStyleSheet` 全局样式表** —— 会让 `WA_TranslucentBackground` 窗口出白底,样式只设在具体控件上。
3. **加 `NoDropShadowWindowHint`** —— macOS 给无边框窗口自动加投影,透明窗口 + 动画内容会渲染出一块残影矩形,叠在浅色窗口上就是"白底"。
4. **`Qt.Tool` 窗口失焦会隐藏** —— 加 `WA_MacAlwaysShowToolWindow`。

## Credits

- 所有 GIF 来自 [clawd-emotes-skill](https://github.com/xixicc186/clawd-emotes-skill)(MIT,见 `gallery/LICENSE-clawd-emotes`),像素螃蟹形象灵感来自 [clawd-on-desk](https://github.com/rullerzhou-afk/clawd-on-desk)。

## License

MIT
