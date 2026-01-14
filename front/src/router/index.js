import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('../views/Login.vue')
    },
    {
      path: '/register',
      name: 'Register',
      component: () => import('../views/Register.vue')
    },
    {
      path: '/',
      name: 'Layout',
      component: () => import('../views/Layout.vue'),
      redirect: '/chat',
      children: [
        {
          path: 'chat',
          name: 'Chat',
          component: () => import('../views/ChatStudio.vue'),
          meta: { title: 'AI智能对话中心' }
        },
        {
          path: 'courses',
          name: 'Courses',
          component: () => import('../views/Courses.vue'),
          meta: { title: '我的课程' }
        },
        {
          path: 'course/:id',
          name: 'CourseDetail',
          component: () => import('../views/CourseDetail.vue'),
          meta: { title: '课程详情' }
        },
        {
          path: 'course/:courseId/chapter/:chapterId',
          name: 'ChapterLearning',
          component: () => import('../views/ChapterLearning.vue'),
          meta: { title: '章节学习' }
        },
        {
          path: 'practice',
          name: 'Practice',
          component: () => import('../views/Practice.vue'),
          meta: { title: '练习题库' }
        },
        {
          path: 'knowledge',
          name: 'Knowledge',
          component: () => import('../views/Knowledge.vue'),
          meta: { title: '知识库', roles: ['teacher', 'admin'] }
        },
        {
          path: 'user-management',
          name: 'UserManagement',
          component: () => import('../views/UserManagement.vue'),
          meta: { title: '信息管理', roles: ['admin'] }
        },
        {
          path: 'profile',
          name: 'Profile',
          component: () => import('../views/Profile.vue'),
          meta: { title: '个人中心' }
        },
        {
          path: 'blog',
          name: 'Blog',
          component: () => import('../views/BlogStudio.vue'),
          meta: { title: '博客工作室' }
        },
        {
          path: 'blog-studio',
          name: 'BlogStudio',
          component: () => import('../views/BlogStudio.vue'),
          meta: { title: '博客工作室' }
        },
        {
          path: 'podcast',
          name: 'Podcast',
          component: () => import('../views/PodcastStudio.vue'),
          meta: { title: '播客工作室' }
        },
        {
          path: 'roleplay',
          name: 'Roleplay',
          component: () => import('../views/Roleplay.vue'),
          meta: { title: '角色扮演学习' }
        },
        {
          path: 'concept-map',
          name: 'ConceptMap',
          component: () => import('../views/ConceptMap.vue'),
          meta: { title: '概念地图' }
        },
        {
          path: 'multimodal',
          name: 'Multimodal',
          component: () => import('../views/MultimodalStudio.vue'),
          meta: { title: '多模态学习中心' }
        },
        {
          path: 'socratic',
          name: 'Socratic',
          component: () => import('../views/Socratic.vue'),
          meta: { title: '苏格拉底学习' }
        },
        {
          path: 'knowledge-graph',
          name: 'KnowledgeGraph',
          component: () => import('../views/KnowledgeGraph.vue'),
          meta: { title: '知识图谱' }
        },
        {
          path: 'mindmap-studio',
          name: 'MindmapStudio',
          component: () => import('../views/MindmapStudio.vue'),
          meta: { title: '思维导图工作室' }
        },
        {
          path: 'learning-progress',
          name: 'LearningProgress',
          component: () => import('../views/LearningProgress.vue'),
          meta: { title: '我的学习', icon: 'Reading' }
        },
        {
          path: 'wrong-questions',
          name: 'WrongQuestions',
          component: () => import('../views/WrongQuestionBook.vue'),
          meta: { title: '错题本' }
        },
        {
          path: 'notes',
          name: 'Notes',
          component: () => import('../views/Notes.vue'),
          meta: { title: '学习笔记' }
        },
        {
          path: 'comic',
          name: 'ComicGeneration',
          component: () => import('../views/ComicGeneration.vue'),
          meta: { title: '漫画生成' }
        },
        {
          path: 'dashboard',
          name: 'Dashboard',
          component: () => import('../views/Dashboard.vue'),
          meta: { title: '学习分析', icon: 'DataAnalysis' }
        },
        {
          path: 'admin-console',
          name: 'AdminConsole',
          component: () => import('../views/AdminConsole.vue'),
          meta: { title: '管理员控制台', roles: ['admin'] }
        },
        {
          path: 'parallel-tutor',
          name: 'ParallelTutor',
          component: () => import('../views/ParallelTutor.vue'),
          meta: { title: '多Agent并行教学' }
        }
      ]
    }
  ]
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  const user = JSON.parse(localStorage.getItem('user') || 'null')

  // 不需要登录的页面
  const publicPages = ['/login', '/register']
  
  if (!publicPages.includes(to.path) && !token) {
    return next('/login')
  }

  // 检查角色权限
  if (to.meta.roles && user) {
    if (!to.meta.roles.includes(user.role)) {
      return next('/')
    }
  }

  next()
})

export default router
