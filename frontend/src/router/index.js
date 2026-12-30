import { createRouter, createWebHistory } from "vue-router";

const routes = [
    // 根路径：访问 http://localhost:5173 显示 login.vue
    {
        path: '/',
        component: () => import('../components/login.vue')
    },
    {
        path: '/chat',
        meta: { Login: true },
        component: () => import('../components/chat.vue')
    },
    {
        path: '/hello',
        component: () => import('../components/HelloWorld.vue')
    }
]

const router = createRouter({
    history: createWebHistory(),
    routes
})

//
router.beforeEach((to) => {
    const username = localStorage.getItem('username')
    if (to.meta.Login && !username) {
        return '/'                    // 登录页在根路径，跳回 '/'
    }
})

export default router