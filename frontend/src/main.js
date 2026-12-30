// src/main.js
import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
// 字体体系：
//  - Noto Serif SC 900（思源宋体 Heavy）→ 中文史诗大标题
//  - ZCOOL XiaoWei（站酷小薇）→ 古风副标题 / 标签 / 叙事强调
//  - Zhi Mang Xing（志莽行书）→ 「暗影剧场」狂草念白（中文部分）
//  - Cinzel → 拉丁与数字（Shadow / I Am Atomic）
//  - ZCOOL KuaiLe（站酷快乐体）+ Comic Neue → 与智能体对话的正文气泡与输入框（Comic Sans 风格）
import '@fontsource/noto-serif-sc/900.css'
import '@fontsource/zcool-xiaowei/400.css'
import '@fontsource/zhi-mang-xing/400.css'
import '@fontsource/cinzel/700.css'
import '@fontsource/cinzel/900.css'
// 对话区（气泡 / 输入框）→ 站酷快乐体 + Comic Neue，Comic Sans 的圆润手写感（均为 OFL 可商用）
import '@fontsource/zcool-kuaile/400.css'
import '@fontsource/comic-neue/400.css'
import '@fontsource/comic-neue/700.css'
// 对话区（气泡 / 输入框）→ 站酷快乐体 + Comic Neue，Comic Sans 的圆润手写感（均为 OFL 可商用）
import './style.css'
import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(ElementPlus)
app.use(router)
app.mount('#app')