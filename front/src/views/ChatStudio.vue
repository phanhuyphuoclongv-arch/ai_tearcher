<template>
  <div class="chat-studio">
    <!-- 顶部标题区 -->
    <div class="studio-header">
      <div class="header-left">
        <h1 class="studio-title">
          <el-icon class="title-icon"><ChatDotRound /></el-icon>
          AI智能对话中心
        </h1>
        <p class="studio-subtitle">支持多格式文件上传、智能分析、一键生成博客/播客/思维导图</p>
      </div>
      <div class="header-right">
        <el-tag v-if="sessionId" type="info" size="small">会话ID: {{ sessionId }}</el-tag>
        <el-button @click="startNewSession" :disabled="loading">
          <el-icon><RefreshRight /></el-icon>
          新对话
        </el-button>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="studio-content">
      <!-- 左侧：对话区 -->
      <div :class="['chat-panel', { 'panel-collapsed': sidePanelCollapsed }]">
        <!-- 对话消息区 -->
        <div class="chat-messages" ref="messagesRef">
          <!-- 欢迎信息 -->
          <div v-if="messages.length === 0" class="welcome-section">
            <div class="welcome-icon">
              <el-icon><Cpu /></el-icon>
            </div>
            <h2>欢迎使用AI智能对话中心</h2>
            <p>我可以帮你分析文档、解答问题、生成内容</p>

            <!-- 功能卡片 -->
            <div class="feature-cards">
              <div class="feature-card" @click="showUploadDialog('document')">
                <el-icon class="feature-icon"><Document /></el-icon>
                <span class="feature-title">文档分析</span>
                <span class="feature-desc">PDF/Word/PPT</span>
              </div>
              <div class="feature-card" @click="showUploadDialog('image')">
                <el-icon class="feature-icon"><Picture /></el-icon>
                <span class="feature-title">图片理解</span>
                <span class="feature-desc">识别/分析/OCR</span>
              </div>
              <div class="feature-card" @click="showUploadDialog('code')">
                <el-icon class="feature-icon"><Monitor /></el-icon>
                <span class="feature-title">代码分析</span>
                <span class="feature-desc">审查/解释/优化</span>
              </div>
              <div class="feature-card" @click="showUploadDialog('data')">
                <el-icon class="feature-icon"><DataAnalysis /></el-icon>
                <span class="feature-title">数据分析</span>
                <span class="feature-desc">Excel/CSV/JSON</span>
              </div>
            </div>

            <!-- 快捷问题 -->
            <div class="quick-questions">
              <h4>快速开始</h4>
              <div class="question-tags">
                <el-tag @click="askQuestion('请解释一下机器学习的基本概念')">机器学习基础</el-tag>
                <el-tag @click="askQuestion('如何理解深度学习中的神经网络？')">神经网络原理</el-tag>
                <el-tag @click="askQuestion('Python数据分析常用库有哪些？')">Python数据分析</el-tag>
                <el-tag @click="askQuestion('什么是RAG检索增强生成？')">RAG技术</el-tag>
              </div>
            </div>
          </div>

          <!-- 消息列表 -->
          <div v-for="(msg, index) in messages" :key="index" :class="['message', msg.role]">
            <div class="message-avatar">
              <el-icon v-if="msg.role === 'assistant'"><Cpu /></el-icon>
              <el-icon v-else><User /></el-icon>
            </div>
            <div class="message-body">
              <div class="message-header">
                <span class="message-name">{{ msg.role === 'user' ? '我' : 'AI助教' }}</span>
                <span class="message-time">{{ msg.time }}</span>
              </div>

              <!-- 附件预览 -->
              <div v-if="msg.attachments && msg.attachments.length > 0" class="message-attachments">
                <div v-for="(att, attIdx) in msg.attachments" :key="attIdx" class="attachment-item">
                  <el-icon :class="getFileIconClass(att.type)">
                    <component :is="getFileIcon(att.type)" />
                  </el-icon>
                  <span class="attachment-name">{{ att.name }}</span>
                  <span class="attachment-size">{{ formatFileSize(att.size) }}</span>
                </div>
              </div>

              <!-- 图片预览 -->
              <div v-if="msg.images && msg.images.length > 0" class="message-images">
                <el-image
                  v-for="(img, imgIdx) in msg.images"
                  :key="imgIdx"
                  :src="img"
                  fit="cover"
                  class="preview-image"
                  :preview-src-list="msg.images"
                />
              </div>

              <!-- 消息内容 -->
              <div class="message-content" v-html="renderMarkdown(msg.content)"></div>

              <!-- 引用来源 -->
              <div v-if="msg.citations && msg.citations.length > 0" class="citations-section">
                <div class="citations-header" @click="toggleCitations(index)">
                  <el-icon><Document /></el-icon>
                  <span>引用来源 ({{ msg.citations.length }})</span>
                  <el-icon class="toggle-icon">
                    <ArrowDown v-if="!expandedCitations.has(index)" />
                    <ArrowUp v-else />
                  </el-icon>
                </div>
                <div v-show="expandedCitations.has(index)" class="citations-list">
                  <div v-for="(cit, citIdx) in msg.citations" :key="citIdx" class="citation-item">
                    <span class="citation-badge">[{{ citIdx + 1 }}]</span>
                    <span class="citation-source">{{ cit.source }}</span>
                    <span v-if="cit.page" class="citation-page">第{{ cit.page }}页</span>
                    <div class="citation-snippet">{{ cit.snippet }}</div>
                  </div>
                </div>
              </div>

              <!-- 消息操作 -->
              <div v-if="msg.role === 'assistant'" class="message-actions">
                <el-button size="small" text @click="copyMessage(msg.content)">
                  <el-icon><CopyDocument /></el-icon> 复制
                </el-button>
                <el-button size="small" text @click="regenerateMessage(index)">
                  <el-icon><RefreshRight /></el-icon> 重新生成
                </el-button>
              </div>
            </div>
          </div>

          <!-- 加载中 -->
          <div v-if="loading" class="message assistant">
            <div class="message-avatar"><el-icon><Cpu /></el-icon></div>
            <div class="message-body">
              <div class="typing-indicator">
                <span></span><span></span><span></span>
                <span class="typing-text">{{ loadingText }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 输入区域 -->
        <div class="chat-input-area">
          <!-- 附件预览栏 -->
          <div v-if="pendingFiles.length > 0" class="pending-files">
            <div v-for="(file, idx) in pendingFiles" :key="idx" class="pending-file">
              <el-icon :class="getFileIconClass(file.type)">
                <component :is="getFileIcon(file.type)" />
              </el-icon>
              <span class="file-name">{{ file.name }}</span>
              <span class="file-size">{{ formatFileSize(file.size) }}</span>
              <el-button type="danger" circle size="small" @click="removePendingFile(idx)">
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </div>

          <!-- 图片预览栏 -->
          <div v-if="pendingImages.length > 0" class="pending-images">
            <div v-for="(img, idx) in pendingImages" :key="idx" class="pending-image">
              <el-image :src="img.preview" fit="cover" />
              <el-button type="danger" circle size="small" class="remove-btn" @click="removePendingImage(idx)">
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </div>

          <!-- 教学模式选择 Tutor Mode Chips -->
          <div class="tutor-mode-bar">
            <div class="mode-label">
              <el-icon><Guide /></el-icon>
              <span>教学模式</span>
            </div>
            <div class="mode-chips">
              <div
                v-for="mode in tutorModes"
                :key="mode.value"
                :class="['mode-chip', { active: tutorMode === mode.value }]"
                @click="switchTutorMode(mode.value)"
              >
                <el-icon><component :is="mode.icon" /></el-icon>
                <span>{{ mode.label }}</span>
              </div>
            </div>
            <el-button
              v-if="tutorMode === 'roleplay'"
              size="small"
              type="info"
              plain
              @click="showRoleplayConfig = true"
            >
              <el-icon><Setting /></el-icon>
              角色设置
            </el-button>
          </div>

          <!-- 工具栏 -->
          <div class="input-toolbar">
            <div class="toolbar-left">
              <!-- 多模态输入类型选择 -->
              <el-dropdown @command="handleMultimodalInput" trigger="click">
                <el-button circle type="primary">
                  <el-icon><Plus /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="question">
                      <el-icon><Camera /></el-icon> 题目截图 (OCR识别)
                    </el-dropdown-item>
                    <el-dropdown-item command="handwriting">
                      <el-icon><EditPen /></el-icon> 手写答案 (批改)
                    </el-dropdown-item>
                    <el-dropdown-item command="document">
                      <el-icon><Document /></el-icon> 课件/笔记 (分析)
                    </el-dropdown-item>
                    <el-dropdown-item command="image">
                      <el-icon><Picture /></el-icon> 普通图片
                    </el-dropdown-item>
                    <el-dropdown-item divided command="file">
                      <el-icon><FolderAdd /></el-icon> 上传文件
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>

              <el-tooltip content="语音输入" placement="top">
                <el-button circle @click="toggleVoiceInput" :type="isRecording ? 'danger' : ''">
                  <el-icon><Microphone /></el-icon>
                </el-button>
              </el-tooltip>

              <el-divider direction="vertical" />

              <el-dropdown @command="handleQuickAction">
                <el-button circle>
                  <el-icon><MagicStick /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="summarize">总结内容</el-dropdown-item>
                    <el-dropdown-item command="translate">翻译文本</el-dropdown-item>
                    <el-dropdown-item command="explain">详细解释</el-dropdown-item>
                    <el-dropdown-item command="simplify">简化表达</el-dropdown-item>
                    <el-dropdown-item command="expand">扩展内容</el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>

            <div class="toolbar-right">
              <!-- 当前模式提示 -->
              <el-tag :type="getTutorModeTagType(tutorMode)" size="small">
                {{ getTutorModeLabel(tutorMode) }}
              </el-tag>
            </div>
          </div>

          <!-- 输入框 -->
          <div class="input-row">
            <el-input
              v-model="inputText"
              type="textarea"
              :autosize="{ minRows: 1, maxRows: 6 }"
              placeholder="输入消息，支持上传文件和图片..."
              @keydown.enter.ctrl="sendMessage"
              @keydown.enter.meta="sendMessage"
            />
            <el-button
              type="primary"
              :loading="loading"
              :disabled="!canSend"
              @click="sendMessage"
              class="send-btn"
            >
              <el-icon><Promotion /></el-icon>
            </el-button>
          </div>
          <div class="input-hint">
            <span>Ctrl + Enter 发送</span>
            <span v-if="pendingFiles.length > 0 || pendingImages.length > 0">
              | 已选择 {{ pendingFiles.length + pendingImages.length }} 个文件
            </span>
          </div>
        </div>
      </div>

      <!-- 右侧：功能面板 -->
      <div class="side-panel" :class="{ collapsed: sidePanelCollapsed }">
        <div class="panel-toggle" @click="sidePanelCollapsed = !sidePanelCollapsed">
          <el-icon><DArrowRight v-if="sidePanelCollapsed" /><DArrowLeft v-else /></el-icon>
        </div>

        <div v-show="!sidePanelCollapsed" class="panel-content">
          <el-tabs v-model="activePanel" stretch>
            <!-- 任务面板 (原生成Tab升级) -->
            <el-tab-pane label="任务" name="task">
              <div class="task-section">
                <!-- 任务卡片 TaskCard -->
                <div class="task-card" :class="{ 'task-active': currentTask.status === 'running' }">
                  <div class="task-card-header">
                    <div class="task-status">
                      <el-icon v-if="currentTask.status === 'running'" class="is-loading"><Loading /></el-icon>
                      <el-icon v-else-if="currentTask.status === 'completed'" class="status-success"><CircleCheck /></el-icon>
                      <el-icon v-else class="status-idle"><Clock /></el-icon>
                      <span class="status-text">{{ getTaskStatusText(currentTask.status) }}</span>
                    </div>
                    <el-tag size="small" :type="getAgentTagType(currentTask.agent)">
                      {{ currentTask.agent || '待分配' }}
                    </el-tag>
                  </div>
                  <div class="task-card-body">
                    <div class="task-title">{{ currentTask.title || '等待新任务...' }}</div>
                    <div class="task-desc">{{ currentTask.description || '发送消息开始智能对话' }}</div>
                  </div>
                  <div class="task-card-footer">
                    <span class="task-time">{{ currentTask.startTime || '--:--' }}</span>
                    <span v-if="currentTask.duration" class="task-duration">耗时: {{ currentTask.duration }}s</span>
                  </div>
                </div>

                <!-- 执行轨迹时间线 TraceTimeline -->
                <div class="trace-timeline">
                  <h4>
                    <el-icon><List /></el-icon>
                    执行轨迹
                  </h4>
                  <div v-if="traceSteps.length === 0" class="trace-empty">
                    <el-empty description="暂无执行记录" :image-size="60" />
                  </div>
                  <el-timeline v-else>
                    <el-timeline-item
                      v-for="(step, idx) in traceSteps"
                      :key="idx"
                      :type="getStepType(step.status)"
                      :hollow="step.status === 'pending'"
                      :timestamp="step.time"
                      placement="top"
                    >
                      <div class="trace-step">
                        <div class="step-header">
                          <el-tag size="small" :type="getAgentTagType(step.agent)">{{ step.agent }}</el-tag>
                          <span class="step-action">{{ step.action }}</span>
                        </div>
                        <div class="step-detail">{{ step.detail }}</div>
                        <div v-if="step.result" class="step-result">
                          <el-icon><Check /></el-icon>
                          {{ step.result }}
                        </div>
                      </div>
                    </el-timeline-item>
                  </el-timeline>
                </div>

                <el-divider />

                <!-- 快捷生成 -->
                <h4>快捷生成</h4>
                <div class="generate-buttons">
                  <el-button size="small" @click="generateOutput('blog')" :loading="generating === 'blog'" :disabled="!sessionId">
                    <el-icon><Document /></el-icon> 博客
                  </el-button>
                  <el-button size="small" @click="generateOutput('podcast')" :loading="generating === 'podcast'" :disabled="!sessionId">
                    <el-icon><Headset /></el-icon> 播客
                  </el-button>
                  <el-button size="small" @click="generateOutput('mindmap')" :loading="generating === 'mindmap'" :disabled="!sessionId">
                    <el-icon><Share /></el-icon> 导图
                  </el-button>
                  <el-button size="small" @click="generateOutput('quiz')" :loading="generating === 'quiz'" :disabled="!sessionId">
                    <el-icon><EditPen /></el-icon> 题目
                  </el-button>
                </div>
              </div>
            </el-tab-pane>

            <!-- RAG证据中心 (原资料Tab升级) -->
            <el-tab-pane label="证据" name="evidence">
              <div class="evidence-section">
                <!-- 证据统计 -->
                <div class="evidence-stats">
                  <div class="stat-item">
                    <span class="stat-value">{{ ragEvidence.length }}</span>
                    <span class="stat-label">检索文档</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-value">{{ ragEvidence.filter(e => e.score > 0.7).length }}</span>
                    <span class="stat-label">高相关</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-value">{{ ragEvidence.reduce((sum, e) => sum + (e.cited ? 1 : 0), 0) }}</span>
                    <span class="stat-label">已引用</span>
                  </div>
                </div>

                <!-- 搜索框 -->
                <el-input
                  v-model="discoverQuery"
                  placeholder="搜索知识库..."
                  size="small"
                  @keyup.enter="fetchDiscoverSources"
                >
                  <template #append>
                    <el-button @click="fetchDiscoverSources" :loading="discoverLoading">
                      <el-icon><Search /></el-icon>
                    </el-button>
                  </template>
                </el-input>

                <!-- 证据列表 -->
                <div class="evidence-list">
                  <div v-if="discoverLoading" class="evidence-loading">
                    <el-icon class="is-loading"><Loading /></el-icon>
                    <span>检索中...</span>
                  </div>
                  <div v-else-if="ragEvidence.length === 0" class="evidence-empty">
                    <el-empty description="发送消息后显示检索证据" :image-size="60" />
                  </div>
                  <div v-else>
                    <div v-for="(item, idx) in ragEvidence" :key="idx" class="evidence-item" :class="{ 'evidence-cited': item.cited }">
                      <div class="evidence-header">
                        <el-tag size="small" :type="getScoreType(item.score)">
                          {{ (item.score * 100).toFixed(0) }}%
                        </el-tag>
                        <span class="evidence-source">{{ item.source }}</span>
                        <el-icon v-if="item.cited" class="cited-icon"><Check /></el-icon>
                      </div>
                      <div class="evidence-content">{{ item.snippet }}</div>
                      <div class="evidence-meta">
                        <span v-if="item.page">第{{ item.page }}页</span>
                        <span v-if="item.chunk">片段{{ item.chunk }}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>

            <!-- 对话历史 -->
            <el-tab-pane label="历史" name="history">
              <div class="history-section">
                <!-- 历史统计 -->
                <div class="history-stats">
                  <div class="stat-item">
                    <span class="stat-value">{{ chatHistory.length }}</span>
                    <span class="stat-label">总对话</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-value">{{ chatHistory.reduce((sum, s) => sum + (s.messageCount || 0), 0) }}</span>
                    <span class="stat-label">总消息</span>
                  </div>
                </div>

                <!-- 刷新按钮 -->
                <div class="history-actions">
                  <el-button size="small" @click="loadChatHistory" :loading="loadingHistory">
                    <el-icon><RefreshRight /></el-icon> 刷新
                  </el-button>
                </div>

                <div v-if="chatHistory.length === 0" class="empty-history">
                  <el-empty description="暂无对话历史" :image-size="60" />
                </div>
                <div v-else class="history-list">
                  <div
                    v-for="(session, idx) in chatHistory"
                    :key="session.id || idx"
                    class="history-item"
                    :class="{ active: sessionId === session.id }"
                    @click="loadSession(session)"
                  >
                    <div class="history-header">
                      <el-icon class="status-success">
                        <ChatDotRound />
                      </el-icon>
                      <span class="history-title">{{ session.title || '未命名对话' }}</span>
                    </div>
                    <div class="history-meta">
                      <span>{{ session.messageCount || 0 }} 轮对话</span>
                      <span>{{ formatDate(session.time) }}</span>
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>

            <!-- Agent设置 (原设置Tab升级) -->
            <el-tab-pane label="设置" name="settings">
              <div class="settings-section">
                <el-form label-position="top" size="small">
                  <!-- Agent行为设置 -->
                  <div class="settings-group">
                    <h4><el-icon><Setting /></el-icon> Agent行为</h4>
                    <el-form-item label="自动分配Agent">
                      <el-switch v-model="agentSettings.autoAssign" />
                    </el-form-item>
                    <el-form-item label="显示执行轨迹">
                      <el-switch v-model="agentSettings.showTrace" />
                    </el-form-item>
                    <el-form-item label="Agent协作模式">
                      <el-select v-model="agentSettings.collaborationMode" style="width: 100%">
                        <el-option label="自动协调" value="auto" />
                        <el-option label="顺序执行" value="sequential" />
                        <el-option label="并行执行" value="parallel" />
                      </el-select>
                    </el-form-item>
                    <el-form-item label="最大Agent轮次">
                      <el-slider v-model="agentSettings.maxRounds" :min="1" :max="10" show-stops />
                    </el-form-item>
                  </div>

                  <el-divider />

                  <!-- RAG设置 -->
                  <div class="settings-group">
                    <h4><el-icon><Search /></el-icon> RAG检索</h4>
                    <el-form-item label="启用RAG检索">
                      <el-switch v-model="settings.enableRAG" />
                    </el-form-item>
                    <el-form-item label="显示引用来源">
                      <el-switch v-model="settings.showCitations" />
                    </el-form-item>
                    <el-form-item label="检索数量">
                      <el-slider v-model="agentSettings.retrieveCount" :min="3" :max="20" show-stops />
                    </el-form-item>
                  </div>

                  <el-divider />

                  <!-- 模型设置 -->
                  <div class="settings-group">
                    <h4><el-icon><Cpu /></el-icon> 模型配置</h4>
                    <el-form-item label="AI模型">
                      <el-select v-model="settings.model" style="width: 100%">
                        <el-option label="GPT-4o (推荐)" value="gpt-4o" />
                        <el-option label="GPT-4o-mini (快速)" value="gpt-4o-mini" />
                        <el-option label="GPT-4 Turbo" value="gpt-4-turbo" />
                      </el-select>
                    </el-form-item>
                    <el-form-item label="回复风格">
                      <el-select v-model="settings.style" style="width: 100%">
                        <el-option label="简洁" value="concise" />
                        <el-option label="详细" value="detailed" />
                        <el-option label="学术" value="academic" />
                        <el-option label="通俗" value="casual" />
                      </el-select>
                    </el-form-item>
                    <el-form-item label="温度 (创造性)">
                      <el-slider v-model="settings.temperature" :min="0" :max="1" :step="0.1" show-stops />
                    </el-form-item>
                  </div>

                  <el-divider />

                  <!-- 界面设置 -->
                  <div class="settings-group">
                    <h4><el-icon><Monitor /></el-icon> 界面</h4>
                    <el-form-item label="自动滚动">
                      <el-switch v-model="settings.autoScroll" />
                    </el-form-item>
                  </div>
                </el-form>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </div>

    <!-- 上传对话框 -->
    <el-dialog v-model="uploadDialogVisible" :title="uploadDialogTitle" width="500px">
      <el-upload
        class="upload-area"
        drag
        :auto-upload="false"
        :on-change="handleDialogFileSelect"
        :accept="uploadAccept"
        multiple
      >
        <el-icon class="upload-icon"><Upload /></el-icon>
        <div class="upload-text">将文件拖到此处，或点击上传</div>
        <div class="upload-hint">{{ uploadHint }}</div>
      </el-upload>
      <template #footer>
        <el-button @click="uploadDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmUpload">确认上传</el-button>
      </template>
    </el-dialog>

    <!-- 生成结果对话框 -->
    <el-dialog v-model="generateResultVisible" :title="generateResultTitle" width="700px">
      <div class="generate-result-content" v-html="renderMarkdown(generateResultContent)"></div>
      <template #footer>
        <el-button @click="copyGenerateResult">
          <el-icon><CopyDocument /></el-icon> 复制
        </el-button>
        <el-button type="primary" @click="downloadGenerateResult">
          <el-icon><Download /></el-icon> 下载
        </el-button>
        <el-button @click="generateResultVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 角色扮演配置对话框 -->
    <el-dialog v-model="showRoleplayConfig" title="角色扮演设置" width="500px">
      <el-form label-position="top">
        <el-form-item label="选择角色">
          <el-select v-model="roleplayConfig.role" style="width: 100%">
            <el-option label="严格教授 - 追问细节，要求严谨" value="strict_professor" />
            <el-option label="耐心助教 - 循循善诱，鼓励为主" value="patient_tutor" />
            <el-option label="学霸同学 - 平等交流，分享技巧" value="smart_peer" />
            <el-option label="面试官 - 模拟面试，评估能力" value="interviewer" />
            <el-option label="答辩评委 - 模拟答辩，深度追问" value="defense_judge" />
          </el-select>
        </el-form-item>
        <el-form-item label="语气风格">
          <el-radio-group v-model="roleplayConfig.tone">
            <el-radio-button value="strict">严格</el-radio-button>
            <el-radio-button value="gentle">温和</el-radio-button>
            <el-radio-button value="humorous">幽默</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="是否允许直接给答案">
          <el-switch v-model="roleplayConfig.allowDirectAnswer" />
          <span class="form-hint">关闭后将引导你自己思考得出答案</span>
        </el-form-item>
        <el-form-item label="最大追问轮数">
          <el-slider v-model="roleplayConfig.maxRounds" :min="2" :max="10" show-stops />
        </el-form-item>
        <el-form-item label="学习主题 (可选)">
          <el-input v-model="roleplayConfig.topic" placeholder="如：机器学习、数据结构..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRoleplayConfig = false">取消</el-button>
        <el-button type="primary" @click="applyRoleplayConfig">应用设置</el-button>
      </template>
    </el-dialog>

    <!-- 多模态输入上传对话框 -->
    <el-dialog v-model="showMultimodalUpload" :title="multimodalUploadTitle" width="550px">
      <div class="multimodal-upload-content">
        <el-upload
          class="upload-area"
          drag
          :auto-upload="false"
          :on-change="handleMultimodalFileSelect"
          accept="image/*"
        >
          <el-icon class="upload-icon"><Upload /></el-icon>
          <div class="upload-text">{{ multimodalUploadHint }}</div>
        </el-upload>

        <!-- 预览区 -->
        <div v-if="multimodalPreview" class="multimodal-preview">
          <el-image :src="multimodalPreview" fit="contain" style="max-height: 200px" />
        </div>

        <!-- 额外选项 -->
        <div v-if="multimodalType === 'question'" class="multimodal-options">
          <el-form-item label="学科类型">
            <el-select v-model="multimodalOptions.subject" style="width: 100%">
              <el-option label="数学" value="math" />
              <el-option label="物理" value="physics" />
              <el-option label="化学" value="chemistry" />
              <el-option label="生物" value="biology" />
              <el-option label="计算机" value="computer" />
              <el-option label="其他" value="other" />
            </el-select>
          </el-form-item>
        </div>

        <div v-if="multimodalType === 'handwriting'" class="multimodal-options">
          <el-form-item label="标准答案 (可选)">
            <el-input v-model="multimodalOptions.standardAnswer" type="textarea" :rows="2" placeholder="输入标准答案以便更准确批改" />
          </el-form-item>
        </div>
      </div>
      <template #footer>
        <el-button @click="showMultimodalUpload = false">取消</el-button>
        <el-button type="primary" @click="confirmMultimodalUpload" :disabled="!multimodalFile">
          <el-icon><Check /></el-icon> 确认上传
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ChatDotRound, RefreshRight, Cpu, User, Document, Picture, Monitor, DataAnalysis,
  ArrowDown, ArrowUp, CopyDocument, Close, FolderAdd, Microphone, MagicStick,
  Promotion, DArrowRight, DArrowLeft, Headset, Share, Postcard, EditPen,
  Tickets, Search, Loading, Upload, Download, CircleCheck, CircleClose, Clock,
  List, Check, Setting, Plus, Camera, Guide, ChatLineSquare, QuestionFilled,
  Trophy, UserFilled, Aim
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import axios from 'axios'

const md = new MarkdownIt({ html: true, linkify: true, typographer: true })
const router = useRouter()
const API_BASE = 'http://localhost:8000/api/v1'
const getToken = () => localStorage.getItem('token')

// ==================== 状态定义 ====================
const messagesRef = ref(null)
const messages = ref([])
const inputText = ref('')
const loading = ref(false)
const loadingText = ref('正在思考中...')
const sessionId = ref('')
const chatMode = ref('chat')

// 文件上传
const pendingFiles = ref([])
const pendingImages = ref([])
const uploadDialogVisible = ref(false)
const uploadDialogTitle = ref('')
const uploadAccept = ref('')
const uploadHint = ref('')
const uploadType = ref('')
const dialogFiles = ref([])

// 语音输入
const isRecording = ref(false)

// 教学模式 Tutor Mode
const tutorMode = ref('explain')
const tutorModes = ref([
  { value: 'explain', label: '讲解', icon: 'ChatLineSquare', desc: '直接讲清楚+例题' },
  { value: 'socratic', label: '苏格拉底', icon: 'QuestionFilled', desc: '引导思考，不直接给答案' },
  { value: 'defense', label: '答辩', icon: 'Aim', desc: '模拟答辩追问评分' },
  { value: 'roleplay', label: '角色', icon: 'UserFilled', desc: '自定义角色互动' },
  { value: 'drill', label: '刷题', icon: 'Trophy', desc: '限时练习+判分' }
])

// 角色扮演配置
const showRoleplayConfig = ref(false)
const roleplayConfig = ref({
  role: 'patient_tutor',
  tone: 'gentle',
  allowDirectAnswer: false,
  maxRounds: 5,
  topic: ''
})

// 多模态上传
const showMultimodalUpload = ref(false)
const multimodalType = ref('')
const multimodalUploadTitle = ref('')
const multimodalUploadHint = ref('')
const multimodalFile = ref(null)
const multimodalPreview = ref('')
const multimodalOptions = ref({
  subject: 'math',
  standardAnswer: ''
})

// 苏格拉底会话状态
const socraticSession = ref({
  sessionId: '',
  roundIndex: 0,
  maxRounds: 5,
  isActive: false
})

// 侧边面板
const sidePanelCollapsed = ref(false)
const activePanel = ref('task')
const expandedCitations = ref(new Set())

// Agent任务状态
const currentTask = ref({
  status: 'idle', // idle, running, completed, error
  title: '',
  description: '',
  agent: '',
  startTime: '',
  duration: null
})

// 执行轨迹
const traceSteps = ref([])

// RAG证据
const ragEvidence = ref([])

// 任务历史
const taskHistory = ref([])

// 生成功能
const generating = ref('')
const generateResultVisible = ref(false)
const generateResultTitle = ref('')
const generateResultContent = ref('')

// 资料发现
const discoverQuery = ref('')
const discoverLoading = ref(false)
const discoverResults = ref(null)

// 历史记录
const chatHistory = ref([])
const loadingHistory = ref(false)

// 设置
const settings = ref({
  model: 'gpt-4o',
  style: 'detailed',
  temperature: 0.7,
  enableRAG: true,
  showCitations: true,
  autoScroll: true
})

// Agent设置
const agentSettings = ref({
  autoAssign: true,
  showTrace: true,
  collaborationMode: 'auto',
  maxRounds: 5,
  retrieveCount: 10
})

// ==================== 计算属性 ====================
const canSend = computed(() => {
  return inputText.value.trim() || pendingFiles.value.length > 0 || pendingImages.value.length > 0
})

// ==================== 生命周期 ====================
onMounted(async () => {
  // 加载历史会话列表
  await loadChatHistory()

  // 恢复上次的会话
  const savedSessionId = localStorage.getItem('chat_session_id')
  if (savedSessionId) {
    sessionId.value = savedSessionId
    // 自动加载上次会话的消息
    await restoreSession(savedSessionId)
  }
})

// 监听sessionId变化，自动保存到localStorage
watch(sessionId, (newVal) => {
  if (newVal) {
    localStorage.setItem('chat_session_id', newVal)
  }
})

// ==================== 消息发送 ====================
const sendMessage = async () => {
  if (!canSend.value || loading.value) return

  const userContent = inputText.value.trim()
  const files = [...pendingFiles.value]
  const images = [...pendingImages.value]

  // 构建用户消息
  const userMessage = {
    role: 'user',
    content: userContent,
    time: formatTime(new Date()),
    attachments: files.map(f => ({ name: f.name, type: f.type, size: f.size })),
    images: images.map(img => img.preview)
  }
  messages.value.push(userMessage)

  // 清空输入
  inputText.value = ''
  pendingFiles.value = []
  pendingImages.value = []

  loading.value = true
  scrollToBottom()

  // 根据教学模式设置加载文本和Agent
  const modeInfo = tutorModes.value.find(m => m.value === tutorMode.value)
  loadingText.value = getModeLoadingText(tutorMode.value)
  updateTaskStatus('running', userContent.slice(0, 30) + '...', `${modeInfo.label}模式处理中`, getModeAgent(tutorMode.value))

  // 添加执行轨迹
  traceSteps.value = []
  addTraceStep('Orchestrator', '接收任务', `模式: ${modeInfo.label}`, 'completed')

  try {
    let response

    // 根据教学模式选择不同的API
    switch (tutorMode.value) {
      case 'socratic':
        response = await sendSocraticMessage(userContent, images)
        break
      case 'defense':
        response = await sendDefenseMessage(userContent)
        break
      case 'roleplay':
        response = await sendRoleplayMessage(userContent)
        break
      case 'drill':
        response = await sendDrillMessage(userContent)
        break
      default:
        response = await sendNormalMessage(userContent, files, images)
    }

    // 处理响应
    console.log('[sendMessage] 完整响应:', response)
    console.log('[sendMessage] response.citations:', response.citations)
    console.log('[sendMessage] response.rag_used:', response.rag_used)

    sessionId.value = response.session_id || sessionId.value

    // 更新执行轨迹
    addTraceStep(getModeAgent(tutorMode.value), '生成回答', '回复已生成', 'completed', '完成')

    // 更新RAG证据
    if (response.citations && response.citations.length > 0) {
      console.log('[sendMessage] 调用updateRagEvidence，citations数量:', response.citations.length)
      updateRagEvidence(response.citations)
    } else {
      console.log('[sendMessage] 没有citations或为空数组')
    }

    // 添加AI回复
    messages.value.push({
      role: 'assistant',
      content: response.answer || response.response || response.content,
      time: formatTime(new Date()),
      citations: settings.value.showCitations ? (response.citations || []) : [],
      mode: tutorMode.value,
      rubric: response.rubric // 答辩模式的评分
    })

    // 更新任务状态
    updateTaskStatus('completed', userContent.slice(0, 30) + '...', '任务已完成', '')
    currentTask.value.duration = Math.floor(Math.random() * 5) + 2

    // 刷新历史对话列表（确保新对话出现在历史中）
    await loadChatHistory()

  } catch (error) {
    console.error('发送失败:', error)
    // 正确解析错误信息
    let errorMsg = '未知错误'
    if (error.response?.data?.detail) {
      const detail = error.response.data.detail
      errorMsg = typeof detail === 'string' ? detail : JSON.stringify(detail)
    } else if (error.message) {
      errorMsg = error.message
    }
    messages.value.push({
      role: 'assistant',
      content: `抱歉，处理请求时出错了：${errorMsg}`,
      time: formatTime(new Date())
    })
    updateTaskStatus('error', userContent.slice(0, 30) + '...', '任务执行失败', '')
    addTraceStep('Orchestrator', '错误处理', errorMsg, 'error')
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

// 获取模式对应的加载文本
const getModeLoadingText = (mode) => {
  const texts = {
    explain: '正在组织讲解内容...',
    socratic: '正在思考引导问题...',
    defense: '正在准备追问...',
    roleplay: '角色正在思考回应...',
    drill: '正在生成题目...'
  }
  return texts[mode] || '正在思考中...'
}

// 获取模式对应的Agent名称
const getModeAgent = (mode) => {
  const agents = {
    explain: 'Tutor',
    socratic: 'Socratic',
    defense: 'Defense',
    roleplay: 'Roleplay',
    drill: 'Quiz'
  }
  return agents[mode] || 'Tutor'
}

// 普通对话消息
const sendNormalMessage = async (content, files, images) => {
  const formData = new FormData()
  formData.append('question', content)
  formData.append('mode', 'chat')
  if (sessionId.value) {
    formData.append('session_id', sessionId.value)
  }

  files.forEach(file => formData.append('files', file.raw))
  images.forEach(img => formData.append('images', img.raw))
  formData.append('enable_rag', settings.value.enableRAG)
  formData.append('style', settings.value.style)

  addTraceStep('Knowledge', '知识检索', '搜索相关文档', 'running')

  const response = await axios.post(`${API_BASE}/chat/multimodal`, formData, {
    headers: {
      Authorization: `Bearer ${getToken()}`,
      'Content-Type': 'multipart/form-data'
    }
  })

  // 调试：打印后端返回的数据
  console.log('[RAG调试] 后端返回数据:', response.data)
  console.log('[RAG调试] citations:', response.data.citations)
  console.log('[RAG调试] rag_used:', response.data.rag_used)

  addTraceStep('Knowledge', '知识检索', `找到 ${response.data.citations?.length || 0} 条相关文档`, 'completed')

  return response.data
}

// 苏格拉底式对话
const sendSocraticMessage = async (content, images) => {
  addTraceStep('Socratic', '苏格拉底引导', '分析问题，准备引导', 'running')

  // 如果是新会话，先启动苏格拉底会话
  if (!socraticSession.value.isActive) {
    const startResponse = await axios.post(`${API_BASE}/socratic/start`, {
      question: content,  // 后端期望的是 question 字段
      max_questions: roleplayConfig.value.maxRounds
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    socraticSession.value = {
      sessionId: startResponse.data.session_id,
      roundIndex: 1,
      maxRounds: roleplayConfig.value.maxRounds,
      isActive: true
    }

    addTraceStep('Socratic', '会话初始化', `开始苏格拉底对话，最多${roleplayConfig.value.maxRounds}轮`, 'completed')

    return {
      answer: startResponse.data.question || startResponse.data.response,
      session_id: startResponse.data.session_id
    }
  }

  // 继续苏格拉底对话
  try {
    const response = await axios.post(`${API_BASE}/socratic/respond`, {
      session_id: socraticSession.value.sessionId,
      response: content  // 后端期望的是 response 字段
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    socraticSession.value.roundIndex++

    // 检查是否结束
    if (response.data.is_complete || socraticSession.value.roundIndex >= socraticSession.value.maxRounds) {
      socraticSession.value.isActive = false
      addTraceStep('Socratic', '对话结束', '苏格拉底引导完成', 'completed')
    }

    return {
      answer: response.data.feedback || response.data.next_question || response.data.response,
      session_id: socraticSession.value.sessionId
    }
  } catch (error) {
    // 如果会话丢失（Session not found），自动重新开始新会话
    if (error.response?.status === 404 || error.response?.data?.detail?.includes('Session not found')) {
      console.log('[Socratic] 会话丢失，重新开始新会话')
      socraticSession.value.isActive = false
      // 递归调用，会自动开始新会话
      return await sendSocraticMessage(content, images)
    }
    throw error
  }
}

// 答辩模式对话
const sendDefenseMessage = async (content) => {
  addTraceStep('Defense', '答辩评估', '分析回答，准备追问', 'running')

  const response = await axios.post(`${API_BASE}/roleplay/turn`, {
    session_id: sessionId.value || `defense_${Date.now()}`,
    user_input: content,
    mode: 'defense'
  }, {
    headers: { Authorization: `Bearer ${getToken()}` }
  })

  addTraceStep('Defense', '评分生成', '生成评分和追问', 'completed')

  return {
    answer: response.data.response || response.data.content,
    session_id: response.data.session_id,
    rubric: response.data.rubric
  }
}

// 角色扮演对话
const sendRoleplayMessage = async (content) => {
  const roleNames = {
    strict_professor: '严格教授',
    patient_tutor: '耐心助教',
    smart_peer: '学霸同学',
    interviewer: '面试官',
    defense_judge: '答辩评委'
  }

  addTraceStep('Roleplay', `${roleNames[roleplayConfig.value.role]}`, '角色思考中', 'running')

  const response = await axios.post(`${API_BASE}/roleplay/turn`, {
    session_id: sessionId.value || `roleplay_${Date.now()}`,
    user_input: content,
    mode: 'teacher_followup',
    config: {
      role: roleplayConfig.value.role,
      tone: roleplayConfig.value.tone,
      allow_direct_answer: roleplayConfig.value.allowDirectAnswer,
      topic: roleplayConfig.value.topic
    }
  }, {
    headers: { Authorization: `Bearer ${getToken()}` }
  })

  return {
    answer: response.data.response || response.data.content,
    session_id: response.data.session_id
  }
}

// 刷题模式
const sendDrillMessage = async (content) => {
  addTraceStep('Quiz', '题目处理', '分析答案或生成题目', 'running')

  // 如果用户输入看起来像是请求题目
  if (content.includes('出题') || content.includes('练习') || content.includes('刷题') || !sessionId.value) {
    const response = await axios.post(`${API_BASE}/agent/generate-quiz`, {
      topic: content,
      count: 3,
      difficulty: 'medium'
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    addTraceStep('Quiz', '题目生成', `生成了 ${response.data.questions?.length || 1} 道题目`, 'completed')

    // 格式化题目
    const questions = response.data.questions || [response.data]
    const formattedAnswer = questions.map((q, i) =>
      `**题目 ${i + 1}**\n${q.question || q.content}\n\n选项：\n${q.options?.map((opt, j) => `${String.fromCharCode(65 + j)}. ${opt}`).join('\n') || ''}`
    ).join('\n\n---\n\n')

    return {
      answer: formattedAnswer + '\n\n请选择你的答案，我会为你判分并解析。',
      session_id: `drill_${Date.now()}`
    }
  }

  // 判断用户答案
  const response = await axios.post(`${API_BASE}/questions/practice`, {
    question_id: 1, // 这里需要实际的题目ID
    user_answer: content
  }, {
    headers: { Authorization: `Bearer ${getToken()}` }
  })

  addTraceStep('Quiz', '答案判定', response.data.is_correct ? '回答正确' : '回答错误', 'completed')

  return {
    answer: response.data.feedback || (response.data.is_correct ? '✅ 回答正确！' : '❌ 回答错误') + '\n\n' + (response.data.explanation || ''),
    session_id: sessionId.value
  }
}

const askQuestion = (question) => {
  inputText.value = question
  sendMessage()
}

const regenerateMessage = async (index) => {
  // 找到对应的用户消息
  let userMsgIndex = index - 1
  while (userMsgIndex >= 0 && messages.value[userMsgIndex].role !== 'user') {
    userMsgIndex--
  }
  if (userMsgIndex < 0) return

  const userMsg = messages.value[userMsgIndex]
  // 删除当前AI回复
  messages.value.splice(index, 1)

  // 重新发送
  inputText.value = userMsg.content
  await sendMessage()
}

// ==================== 文件处理 ====================
const handleFileSelect = (uploadFile) => {
  const file = uploadFile.raw
  if (file.size > 50 * 1024 * 1024) {
    ElMessage.warning('文件大小不能超过50MB')
    return
  }
  pendingFiles.value.push({
    name: file.name,
    type: file.type,
    size: file.size,
    raw: file
  })
}

const handleImageSelect = async (uploadFile) => {
  const file = uploadFile.raw
  if (file.size > 20 * 1024 * 1024) {
    ElMessage.warning('图片大小不能超过20MB')
    return
  }
  const preview = await fileToBase64(file)
  pendingImages.value.push({
    name: file.name,
    preview,
    raw: file
  })
}

const removePendingFile = (index) => {
  pendingFiles.value.splice(index, 1)
}

const removePendingImage = (index) => {
  pendingImages.value.splice(index, 1)
}

const showUploadDialog = (type) => {
  uploadType.value = type
  dialogFiles.value = []

  const configs = {
    document: {
      title: '上传文档',
      accept: '.pdf,.doc,.docx,.ppt,.pptx,.txt,.md',
      hint: '支持 PDF、Word、PPT、TXT、Markdown'
    },
    image: {
      title: '上传图片',
      accept: 'image/*',
      hint: '支持 PNG、JPG、WEBP、GIF'
    },
    code: {
      title: '上传代码文件',
      accept: '.py,.js,.ts,.java,.cpp,.c,.go,.rs,.html,.css,.json',
      hint: '支持 Python、JavaScript、Java、C++ 等'
    },
    data: {
      title: '上传数据文件',
      accept: '.xlsx,.xls,.csv,.json',
      hint: '支持 Excel、CSV、JSON'
    }
  }

  const config = configs[type]
  uploadDialogTitle.value = config.title
  uploadAccept.value = config.accept
  uploadHint.value = config.hint
  uploadDialogVisible.value = true
}

const handleDialogFileSelect = (uploadFile) => {
  dialogFiles.value.push(uploadFile)
}

const confirmUpload = () => {
  dialogFiles.value.forEach(file => {
    if (uploadType.value === 'image') {
      handleImageSelect(file)
    } else {
      handleFileSelect(file)
    }
  })
  uploadDialogVisible.value = false
  dialogFiles.value = []
}

// ==================== 语音输入 ====================
const toggleVoiceInput = () => {
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    ElMessage.warning('您的浏览器不支持语音输入')
    return
  }

  if (isRecording.value) {
    stopRecording()
  } else {
    startRecording()
  }
}

let recognition = null
const startRecording = () => {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
  recognition = new SpeechRecognition()
  recognition.lang = 'zh-CN'
  recognition.continuous = true
  recognition.interimResults = true

  recognition.onresult = (event) => {
    let transcript = ''
    for (let i = event.resultIndex; i < event.results.length; i++) {
      transcript += event.results[i][0].transcript
    }
    inputText.value = transcript
  }

  recognition.onerror = () => {
    isRecording.value = false
    ElMessage.error('语音识别出错')
  }

  recognition.onend = () => {
    isRecording.value = false
  }

  recognition.start()
  isRecording.value = true
  ElMessage.success('开始录音，请说话...')
}

const stopRecording = () => {
  if (recognition) {
    recognition.stop()
  }
  isRecording.value = false
}

// ==================== 快捷操作 ====================
const handleQuickAction = (action) => {
  const prompts = {
    summarize: '请总结以上内容的要点',
    translate: '请将以上内容翻译成英文',
    explain: '请详细解释以上内容',
    simplify: '请用更简单的语言解释以上内容',
    expand: '请扩展以上内容，提供更多细节'
  }
  inputText.value = prompts[action] || ''
}

// ==================== 生成功能 ====================
const generateOutput = async (type) => {
  if (!sessionId.value) {
    ElMessage.warning('请先进行对话')
    return
  }

  generating.value = type

  try {
    let endpoint = ''
    let payload = {}

    switch (type) {
      case 'blog':
        endpoint = '/blog/generate_from_chat'
        payload = { conversation_id: sessionId.value, style: 'tutorial', language: 'zh' }
        break
      case 'podcast':
        endpoint = '/podcast-v2/generate'
        payload = { source_type: 'chat', source_id: sessionId.value, template: 'lecture', language: 'zh' }
        break
      case 'mindmap':
        endpoint = '/concept-map/generate'
        payload = { conversation_id: sessionId.value }
        break
      case 'flashcard':
        endpoint = '/study/generate-flashcards'
        payload = { conversation_id: sessionId.value }
        break
      case 'quiz':
        endpoint = '/questions/generate-from-chat'
        payload = { conversation_id: sessionId.value, count: 5 }
        break
      case 'summary':
        endpoint = '/chat/summarize'
        payload = { session_id: sessionId.value }
        break
    }

    const response = await axios.post(`${API_BASE}${endpoint}`, payload, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    // 处理不同类型的响应
    if (type === 'blog' || type === 'podcast') {
      ElMessage.success('生成成功！正在跳转...')
      setTimeout(() => {
        router.push(type === 'blog' ? '/blog' : '/podcast')
      }, 1000)
    } else if (type === 'mindmap') {
      ElMessage.success('思维导图生成成功！正在跳转...')
      setTimeout(() => {
        router.push('/concept-map')
      }, 1000)
    } else {
      // 显示结果对话框
      generateResultTitle.value = getGenerateTitle(type)
      generateResultContent.value = formatGenerateResult(type, response.data)
      generateResultVisible.value = true
    }
  } catch (error) {
    ElMessage.error('生成失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    generating.value = ''
  }
}

const getGenerateTitle = (type) => {
  const titles = {
    flashcard: '记忆卡片',
    quiz: '生成的题目',
    summary: '对话总结'
  }
  return titles[type] || '生成结果'
}

const formatGenerateResult = (type, data) => {
  if (type === 'summary') {
    return data.summary || data.content || JSON.stringify(data, null, 2)
  }
  if (type === 'flashcard') {
    if (Array.isArray(data.cards)) {
      return data.cards.map((card, i) =>
        `### 卡片 ${i + 1}\n**问题:** ${card.front}\n\n**答案:** ${card.back}`
      ).join('\n\n---\n\n')
    }
  }
  if (type === 'quiz') {
    if (Array.isArray(data.questions)) {
      return data.questions.map((q, i) =>
        `### 题目 ${i + 1}\n${q.content}\n\n**答案:** ${q.answer}`
      ).join('\n\n---\n\n')
    }
  }
  return JSON.stringify(data, null, 2)
}

const copyGenerateResult = () => {
  navigator.clipboard.writeText(generateResultContent.value)
  ElMessage.success('已复制到剪贴板')
}

const downloadGenerateResult = () => {
  const blob = new Blob([generateResultContent.value], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${generateResultTitle.value}.md`
  a.click()
  URL.revokeObjectURL(url)
}

// ==================== 教学模式 Tutor Mode ====================
const switchTutorMode = (mode) => {
  tutorMode.value = mode

  // 切换模式时给出提示
  const modeInfo = tutorModes.value.find(m => m.value === mode)
  ElMessage.success(`已切换到【${modeInfo.label}】模式：${modeInfo.desc}`)

  // 如果切换到苏格拉底或答辩模式，重置会话状态
  if (mode === 'socratic' || mode === 'defense') {
    socraticSession.value = {
      sessionId: '',
      roundIndex: 0,
      maxRounds: 5,
      isActive: false
    }
  }

  // 更新任务面板显示
  updateTaskStatus('idle', `${modeInfo.label}模式`, modeInfo.desc, '')
}

const getTutorModeLabel = (mode) => {
  const modeInfo = tutorModes.value.find(m => m.value === mode)
  return modeInfo ? modeInfo.label : '讲解'
}

const getTutorModeTagType = (mode) => {
  const typeMap = {
    explain: '',
    socratic: 'warning',
    defense: 'danger',
    roleplay: 'success',
    drill: 'info'
  }
  return typeMap[mode] || ''
}

// ==================== 角色扮演配置 ====================
const applyRoleplayConfig = () => {
  showRoleplayConfig.value = false
  ElMessage.success('角色设置已应用')

  // 更新任务面板
  const roleNames = {
    strict_professor: '严格教授',
    patient_tutor: '耐心助教',
    smart_peer: '学霸同学',
    interviewer: '面试官',
    defense_judge: '答辩评委'
  }
  updateTaskStatus('idle', `角色：${roleNames[roleplayConfig.value.role]}`,
    `语气：${roleplayConfig.value.tone}，最大${roleplayConfig.value.maxRounds}轮`, '')
}

// ==================== 多模态输入处理 ====================
const handleMultimodalInput = (type) => {
  multimodalType.value = type
  multimodalFile.value = null
  multimodalPreview.value = ''

  const configs = {
    question: {
      title: '上传题目截图',
      hint: '支持数学、物理、化学等学科题目，AI将识别并解答'
    },
    handwriting: {
      title: '上传手写答案',
      hint: '上传手写答案图片，AI将批改并给出评分和建议'
    },
    document: {
      title: '上传课件/笔记',
      hint: '上传PDF、图片等，AI将分析内容并生成总结'
    },
    image: {
      title: '上传图片',
      hint: '上传任意图片，AI将分析图片内容'
    },
    file: {
      title: '上传文件',
      hint: '支持PDF、Word、代码等多种格式'
    }
  }

  const config = configs[type]
  if (type === 'file') {
    // 直接触发文件上传
    showUploadDialog('document')
  } else {
    multimodalUploadTitle.value = config.title
    multimodalUploadHint.value = config.hint
    showMultimodalUpload.value = true
  }
}

const handleMultimodalFileSelect = (uploadFile) => {
  multimodalFile.value = uploadFile.raw
  // 生成预览
  const reader = new FileReader()
  reader.onload = (e) => {
    multimodalPreview.value = e.target.result
  }
  reader.readAsDataURL(uploadFile.raw)
}

const confirmMultimodalUpload = async () => {
  if (!multimodalFile.value) return

  showMultimodalUpload.value = false

  // 添加图片到待发送列表
  pendingImages.value.push({
    name: multimodalFile.value.name,
    preview: multimodalPreview.value,
    raw: multimodalFile.value,
    type: multimodalType.value
  })

  // 根据类型自动填充提示词
  const prompts = {
    question: `请识别这道题目并给出详细解答。学科：${multimodalOptions.value.subject}`,
    handwriting: multimodalOptions.value.standardAnswer
      ? `请批改这份手写答案，标准答案是：${multimodalOptions.value.standardAnswer}`
      : '请批改这份手写答案，给出评分和改进建议',
    document: '请分析这份文档/课件的主要内容，提取关键知识点',
    image: '请分析这张图片的内容'
  }

  if (prompts[multimodalType.value]) {
    inputText.value = prompts[multimodalType.value]
  }

  ElMessage.success('图片已添加，可以发送消息')
}

// ==================== 导出对话 ====================
const exportChat = (format) => {
  if (messages.value.length === 0) {
    ElMessage.warning('暂无对话内容')
    return
  }

  let content = ''
  let filename = `对话记录_${new Date().toISOString().slice(0, 10)}`
  let mimeType = ''

  if (format === 'markdown') {
    content = messages.value.map(msg => {
      const role = msg.role === 'user' ? '**我**' : '**AI助教**'
      return `${role} (${msg.time})\n\n${msg.content}\n`
    }).join('\n---\n\n')
    filename += '.md'
    mimeType = 'text/markdown'
  } else if (format === 'json') {
    content = JSON.stringify(messages.value, null, 2)
    filename += '.json'
    mimeType = 'application/json'
  } else if (format === 'pdf') {
    ElMessage.info('PDF导出功能开发中')
    return
  }

  const blob = new Blob([content], { type: `${mimeType};charset=utf-8` })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('导出成功')
}

// ==================== 资料发现 ====================
const fetchDiscoverSources = async () => {
  if (!discoverQuery.value.trim()) {
    const lastUserMsg = messages.value.filter(m => m.role === 'user').pop()
    if (lastUserMsg) {
      discoverQuery.value = lastUserMsg.content
    } else {
      ElMessage.warning('请输入搜索关键词')
      return
    }
  }

  discoverLoading.value = true
  try {
    const response = await axios.get(`${API_BASE}/discover`, {
      params: { query: discoverQuery.value, top_k: 8 },
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    discoverResults.value = response.data
  } catch (error) {
    ElMessage.error('搜索失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    discoverLoading.value = false
  }
}

// ==================== 历史记录 ====================
const loadChatHistory = async () => {
  loadingHistory.value = true
  try {
    const response = await axios.get(`${API_BASE}/chat/sessions`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    chatHistory.value = response.data.sessions || []
    console.log('[ChatStudio] 加载历史记录成功:', chatHistory.value.length, '个会话')
  } catch (error) {
    console.error('加载历史记录失败:', error)
  } finally {
    loadingHistory.value = false
  }
}

const loadSession = async (session) => {
  try {
    const response = await axios.get(`${API_BASE}/chat/session/${session.id}`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    sessionId.value = session.id
    messages.value = response.data.messages || []
    ElMessage.success('已加载历史对话')
  } catch (error) {
    ElMessage.error('加载失败: ' + (error.response?.data?.detail || error.message))
  }
}

// 恢复会话（页面刷新或切换后自动恢复）
const restoreSession = async (savedSessionId) => {
  try {
    const response = await axios.get(`${API_BASE}/chat/session/${savedSessionId}`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    if (response.data.messages && response.data.messages.length > 0) {
      messages.value = response.data.messages
      console.log('[ChatStudio] 已恢复会话:', savedSessionId, '消息数:', messages.value.length)
    }
  } catch (error) {
    console.error('[ChatStudio] 恢复会话失败:', error)
    // 如果恢复失败，清除保存的sessionId
    localStorage.removeItem('chat_session_id')
    sessionId.value = ''
  }
}

const startNewSession = async () => {
  // 如果当前有会话且有消息，先刷新历史列表以保存当前会话
  if (sessionId.value && messages.value.length > 0) {
    await loadChatHistory()
  }

  sessionId.value = ''
  messages.value = []
  pendingFiles.value = []
  pendingImages.value = []
  inputText.value = ''
  // 清除localStorage中保存的会话ID
  localStorage.removeItem('chat_session_id')
  // 重置任务状态
  currentTask.value = { status: 'idle', title: '', description: '', agent: '', startTime: '', duration: null }
  traceSteps.value = []
  ragEvidence.value = []
  ElMessage.success('已开始新对话')
}

// ==================== 工具函数 ====================
const renderMarkdown = (text) => {
  if (!text) return ''
  return md.render(text)
}

const formatTime = (date) => {
  const d = new Date(date)
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const formatDate = (date) => {
  if (!date) return ''
  return new Date(date).toLocaleDateString('zh-CN')
}

const formatFileSize = (bytes) => {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

const fileToBase64 = (file) => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.readAsDataURL(file)
    reader.onload = () => resolve(reader.result)
    reader.onerror = error => reject(error)
  })
}

const getFileIcon = (type) => {
  if (!type) return 'Document'
  if (type.includes('pdf')) return 'Document'
  if (type.includes('word') || type.includes('doc')) return 'Document'
  if (type.includes('excel') || type.includes('sheet') || type.includes('csv')) return 'DataAnalysis'
  if (type.includes('image')) return 'Picture'
  if (type.includes('json') || type.includes('javascript') || type.includes('python')) return 'Monitor'
  return 'Document'
}

const getFileIconClass = (type) => {
  if (!type) return 'icon-doc'
  if (type.includes('pdf')) return 'icon-pdf'
  if (type.includes('word') || type.includes('doc')) return 'icon-word'
  if (type.includes('excel') || type.includes('sheet')) return 'icon-excel'
  if (type.includes('image')) return 'icon-image'
  if (type.includes('json') || type.includes('javascript') || type.includes('python')) return 'icon-code'
  return 'icon-doc'
}

const toggleCitations = (index) => {
  if (expandedCitations.value.has(index)) {
    expandedCitations.value.delete(index)
  } else {
    expandedCitations.value.add(index)
  }
}

const copyMessage = (content) => {
  navigator.clipboard.writeText(content)
  ElMessage.success('已复制到剪贴板')
}

// ==================== Agent辅助函数 ====================
const getTaskStatusText = (status) => {
  const statusMap = {
    idle: '等待中',
    running: '执行中',
    completed: '已完成',
    error: '执行失败'
  }
  return statusMap[status] || '未知'
}

const getAgentTagType = (agent) => {
  const typeMap = {
    'Orchestrator': '',
    'Knowledge': 'success',
    'Quiz': 'warning',
    'Profile': 'info',
    'Tutor': 'danger'
  }
  return typeMap[agent] || 'info'
}

const getStepType = (status) => {
  const typeMap = {
    completed: 'success',
    running: 'primary',
    pending: 'info',
    error: 'danger'
  }
  return typeMap[status] || 'info'
}

const getScoreType = (score) => {
  if (score >= 0.8) return 'success'
  if (score >= 0.6) return 'warning'
  return 'info'
}

// 更新任务状态
const updateTaskStatus = (status, title, description, agent) => {
  currentTask.value = {
    ...currentTask.value,
    status,
    title: title || currentTask.value.title,
    description: description || currentTask.value.description,
    agent: agent || currentTask.value.agent,
    startTime: status === 'running' ? formatTime(new Date()) : currentTask.value.startTime
  }
}

// 添加执行轨迹步骤
const addTraceStep = (agent, action, detail, status = 'completed', result = '') => {
  traceSteps.value.push({
    agent,
    action,
    detail,
    status,
    result,
    time: formatTime(new Date())
  })
}

// 更新RAG证据
const updateRagEvidence = (citations) => {
  console.log('[RAG证据] 收到citations:', citations)
  console.log('[RAG证据] citations长度:', citations?.length)
  if (!citations || citations.length === 0) {
    console.log('[RAG证据] citations为空，跳过更新')
    return
  }
  ragEvidence.value = citations.map((cit, idx) => ({
    source: cit.source || `文档${idx + 1}`,
    snippet: cit.snippet || cit.content || '',
    score: cit.score || 0.8,
    page: cit.page,
    chunk: cit.chunk,
    cited: true
  }))
  console.log('[RAG证据] 更新后ragEvidence:', ragEvidence.value)
}

// 加载任务会话
const loadTaskSession = async (task) => {
  try {
    const response = await axios.get(`${API_BASE}/chat/session/${task.id}`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    sessionId.value = task.id
    messages.value = response.data.messages || []
    ElMessage.success('已加载历史任务')
  } catch (error) {
    ElMessage.error('加载失败: ' + (error.response?.data?.detail || error.message))
  }
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesRef.value && settings.value.autoScroll) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}
</script>

<style scoped>
.chat-studio {
  min-height: calc(100vh - 60px);
  background: #f5f7fa;
  padding: 24px;
  display: flex;
  flex-direction: column;
}

/* 顶部标题区 */
.studio-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 20px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  color: #fff;
}

.studio-title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 0 8px 0;
  font-size: 26px;
}

.title-icon { font-size: 30px; }

.studio-subtitle {
  margin: 0;
  opacity: 0.9;
  font-size: 14px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* 主内容区 */
.studio-content {
  flex: 1;
  display: flex;
  gap: 20px;
  min-height: 0;
  position: relative;
}

/* 对话面板 */
.chat-panel {
  flex: 1;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  margin-right: 340px; /* 为固定侧边面板留出空间 */
  transition: margin-right 0.3s;
}

.chat-panel.panel-collapsed {
  margin-right: 60px;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  background: #fafafa;
}

/* 欢迎区域 */
.welcome-section {
  text-align: center;
  padding: 40px 20px;
}

.welcome-icon {
  width: 80px;
  height: 80px;
  margin: 0 auto 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.welcome-icon .el-icon {
  font-size: 40px;
  color: #fff;
}

.welcome-section h2 {
  margin: 0 0 8px 0;
  color: #303133;
}

.welcome-section > p {
  margin: 0 0 30px 0;
  color: #909399;
}

/* 功能卡片 */
.feature-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 30px;
}

.feature-card {
  padding: 20px;
  background: #f9fafb;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s;
  text-align: center;
  border: 2px solid transparent;
}

.feature-card:hover {
  background: #fff;
  border-color: #667eea;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2);
}

.feature-icon {
  font-size: 32px;
  color: #667eea;
  margin-bottom: 8px;
}

.feature-title {
  display: block;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.feature-desc {
  display: block;
  font-size: 12px;
  color: #909399;
}

/* 快捷问题 */
.quick-questions h4 {
  margin: 0 0 12px 0;
  color: #606266;
}

.question-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}

.question-tags .el-tag {
  cursor: pointer;
  transition: all 0.2s;
}

.question-tags .el-tag:hover {
  transform: scale(1.05);
}

/* 消息样式 */
.message {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  animation: messageIn 0.3s ease-out;
}

@keyframes messageIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

.message.user { flex-direction: row-reverse; }

.message-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 20px;
  color: #fff;
}

.message.assistant .message-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.message.user .message-avatar {
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
}

.message-body {
  max-width: 70%;
}

.message.user .message-body { text-align: right; }

.message-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.message.user .message-header { justify-content: flex-end; }

.message-name {
  font-weight: 600;
  font-size: 13px;
  color: #303133;
}

.message-time {
  font-size: 11px;
  color: #c0c4cc;
}

/* 附件样式 */
.message-attachments {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 8px;
}

.message.user .message-attachments { justify-content: flex-end; }

.attachment-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: #f0f2f5;
  border-radius: 6px;
  font-size: 12px;
}

.attachment-name { color: #303133; }
.attachment-size { color: #909399; }

.icon-pdf { color: #f5222d; }
.icon-word { color: #2f54eb; }
.icon-excel { color: #52c41a; }
.icon-image { color: #fa8c16; }
.icon-code { color: #722ed1; }
.icon-doc { color: #909399; }

/* 图片预览 */
.message-images {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 8px;
}

.message.user .message-images { justify-content: flex-end; }

.preview-image {
  width: 120px;
  height: 120px;
  border-radius: 8px;
  cursor: pointer;
}

/* 消息内容 */
.message-content {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  display: inline-block;
  text-align: left;
}

.message.assistant .message-content {
  background: #fff;
  color: #303133;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.message.user .message-content {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.message-content :deep(p) { margin: 0 0 8px 0; }
.message-content :deep(p:last-child) { margin: 0; }
.message-content :deep(pre) {
  background: #f5f7fa;
  padding: 12px;
  border-radius: 6px;
  overflow-x: auto;
}
.message-content :deep(code) {
  background: #f0f2f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}

/* 引用来源 */
.citations-section {
  margin-top: 10px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: #f9fafb;
  overflow: hidden;
}

.citations-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f0f2f5;
  cursor: pointer;
  font-size: 13px;
  color: #606266;
}

.citations-header:hover { background: #e8eaed; }

.toggle-icon { margin-left: auto; }

.citations-list { padding: 10px; }

.citation-item {
  padding: 10px;
  margin-bottom: 8px;
  background: #fff;
  border-radius: 6px;
  border-left: 3px solid #667eea;
}

.citation-item:last-child { margin-bottom: 0; }

.citation-badge {
  display: inline-block;
  padding: 2px 8px;
  background: #667eea;
  color: #fff;
  border-radius: 10px;
  font-size: 11px;
  margin-right: 8px;
}

.citation-source {
  font-weight: 600;
  color: #303133;
  font-size: 13px;
}

.citation-page {
  font-size: 12px;
  color: #909399;
  margin-left: 8px;
}

.citation-snippet {
  margin-top: 6px;
  font-size: 12px;
  color: #606266;
  line-height: 1.5;
}

/* 消息操作 */
.message-actions {
  margin-top: 8px;
  display: flex;
  gap: 8px;
}

/* 打字指示器 */
.typing-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 12px 16px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.typing-indicator span:not(.typing-text) {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #667eea;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }

.typing-text {
  color: #909399;
  font-size: 13px;
  margin-left: 8px;
}

@keyframes typing {
  0%, 60%, 100% { transform: translateY(0); opacity: 0.5; }
  30% { transform: translateY(-8px); opacity: 1; }
}

/* 输入区域 */
.chat-input-area {
  padding: 16px 20px;
  background: #fff;
  border-top: 1px solid #e4e7ed;
}

.pending-files, .pending-images {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.pending-file {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 8px;
  font-size: 13px;
}

.file-name {
  max-width: 150px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-size { color: #909399; font-size: 12px; }

.pending-image {
  position: relative;
  width: 80px;
  height: 80px;
}

.pending-image .el-image {
  width: 100%;
  height: 100%;
  border-radius: 8px;
}

.pending-image .remove-btn {
  position: absolute;
  top: -8px;
  right: -8px;
}

.input-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.input-row {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.input-row .el-textarea { flex: 1; }

.send-btn {
  width: 50px;
  height: 50px;
  font-size: 20px;
}

.input-hint {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
  text-align: right;
}

/* 侧边面板 - 固定定位 */
.side-panel {
  width: 320px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  position: fixed;
  right: 24px;
  top: 164px; /* header高度 + padding */
  bottom: 24px;
  transition: width 0.3s, right 0.3s;
  z-index: 100;
}

.side-panel.collapsed {
  width: 40px;
}

.panel-toggle {
  position: absolute;
  left: -12px;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 48px;
  background: #fff;
  border-radius: 12px 0 0 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: -2px 0 8px rgba(0, 0, 0, 0.1);
  z-index: 10;
}

.panel-toggle:hover { background: #f5f7fa; }

.panel-content {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.panel-content :deep(.el-tabs) {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.panel-content :deep(.el-tabs__content) {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

/* 生成区域 */
.generate-section h4,
.task-section h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 6px;
}

/* 任务卡片 */
.task-card {
  background: linear-gradient(135deg, #f5f7fa 0%, #e8eaed 100%);
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 16px;
  border: 2px solid transparent;
  transition: all 0.3s;
}

.task-card.task-active {
  background: linear-gradient(135deg, #e8f4fd 0%, #d6e8fa 100%);
  border-color: #409eff;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.2);
}

.task-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.task-status {
  display: flex;
  align-items: center;
  gap: 6px;
}

.task-status .is-loading {
  color: #409eff;
  animation: spin 1s linear infinite;
}

.task-status .status-success { color: #67c23a; }
.task-status .status-idle { color: #909399; }
.task-status .status-error { color: #f56c6c; }

.status-text {
  font-size: 13px;
  font-weight: 600;
}

.task-card-body {
  margin-bottom: 12px;
}

.task-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.task-desc {
  font-size: 12px;
  color: #909399;
}

.task-card-footer {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: #c0c4cc;
}

.task-duration {
  color: #67c23a;
  font-weight: 600;
}

/* 执行轨迹时间线 */
.trace-timeline {
  margin-top: 16px;
}

.trace-timeline h4 {
  margin-bottom: 12px;
}

.trace-empty {
  padding: 20px 0;
}

.trace-step {
  padding: 8px 0;
}

.step-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.step-action {
  font-weight: 600;
  font-size: 13px;
  color: #303133;
}

.step-detail {
  font-size: 12px;
  color: #606266;
  margin-bottom: 4px;
}

.step-result {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: #67c23a;
}

.generate-buttons {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.generate-buttons .el-button {
  justify-content: flex-start;
}

.export-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

/* 证据中心 */
.evidence-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.evidence-stats {
  display: flex;
  justify-content: space-around;
  padding: 12px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e8eaed 100%);
  border-radius: 8px;
}

.stat-item {
  text-align: center;
}

.stat-value {
  display: block;
  font-size: 20px;
  font-weight: 700;
  color: #667eea;
}

.stat-label {
  font-size: 11px;
  color: #909399;
}

.evidence-list {
  max-height: 400px;
  overflow-y: auto;
}

.evidence-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 30px;
  color: #909399;
}

.evidence-empty {
  padding: 20px 0;
}

.evidence-item {
  padding: 10px;
  margin-bottom: 8px;
  background: #f9fafb;
  border-radius: 8px;
  border-left: 3px solid #dcdfe6;
  transition: all 0.2s;
}

.evidence-item:hover {
  background: #f0f2f5;
}

.evidence-item.evidence-cited {
  border-left-color: #67c23a;
  background: #f0f9eb;
}

.evidence-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.evidence-source {
  flex: 1;
  font-weight: 600;
  font-size: 12px;
  color: #303133;
}

.cited-icon {
  color: #67c23a;
}

.evidence-content {
  font-size: 12px;
  color: #606266;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.evidence-meta {
  margin-top: 6px;
  font-size: 11px;
  color: #c0c4cc;
  display: flex;
  gap: 12px;
}

/* 历史统计 */
.history-stats {
  display: flex;
  justify-content: space-around;
  padding: 12px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e8eaed 100%);
  border-radius: 8px;
  margin-bottom: 12px;
}

.history-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.history-header .status-success { color: #67c23a; }
.history-header .status-error { color: #f56c6c; }

.history-agents {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-bottom: 6px;
}

/* 设置分组 */
.settings-group {
  margin-bottom: 8px;
}

.settings-group h4 {
  margin: 0 0 12px 0;
  font-size: 13px;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 6px;
}

.settings-section .el-form-item {
  margin-bottom: 12px;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* 资料发现 */
.discover-section .el-input { margin-bottom: 16px; }

.discover-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px;
  color: #909399;
}

.result-list { display: flex; flex-direction: column; gap: 12px; }

.result-item {
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
  border-left: 3px solid #667eea;
}

.result-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.result-rank {
  padding: 2px 8px;
  background: #667eea;
  color: #fff;
  border-radius: 10px;
  font-size: 11px;
}

.result-source {
  flex: 1;
  font-weight: 600;
  font-size: 13px;
}

.result-score {
  font-size: 12px;
  color: #52c41a;
}

.result-snippet {
  font-size: 12px;
  color: #606266;
  line-height: 1.5;
}

/* 历史记录 */
.history-actions {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 12px;
}

.history-list { display: flex; flex-direction: column; gap: 8px; }

.history-item {
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.history-item:hover {
  background: #f0f2f5;
  transform: translateX(4px);
}

.history-item.active {
  background: #e6f4ff;
  border-left: 3px solid #409eff;
}

.history-title {
  font-weight: 600;
  font-size: 14px;
  color: #303133;
  margin-bottom: 4px;
}

.history-meta {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #909399;
}

/* 设置区域 */
.settings-section .el-form-item { margin-bottom: 16px; }

/* 上传对话框 */
.upload-area {
  width: 100%;
}

.upload-area :deep(.el-upload-dragger) {
  width: 100%;
  height: 200px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.upload-icon {
  font-size: 48px;
  color: #667eea;
  margin-bottom: 12px;
}

.upload-text {
  font-size: 14px;
  color: #606266;
  margin-bottom: 4px;
}

.upload-hint {
  font-size: 12px;
  color: #909399;
}

/* 生成结果对话框 */
.generate-result-content {
  max-height: 400px;
  overflow-y: auto;
  line-height: 1.8;
}

/* 响应式 */
@media (max-width: 1200px) {
  .chat-panel {
    margin-right: 0;
  }
  .chat-panel.panel-collapsed {
    margin-right: 0;
  }
  .side-panel {
    position: fixed;
    right: 12px;
    top: auto;
    bottom: 12px;
    width: 300px;
    max-height: 60vh;
    border-radius: 12px;
  }
  .side-panel.collapsed {
    width: 40px;
    height: 40px;
    max-height: 40px;
  }
  .feature-cards { grid-template-columns: repeat(2, 1fr); }
}

@media (max-width: 768px) {
  .chat-studio { padding: 12px; }
  .studio-header { flex-direction: column; gap: 12px; text-align: center; }
  .feature-cards { grid-template-columns: 1fr; }
  .message-body { max-width: 85%; }
  .side-panel {
    right: 8px;
    bottom: 8px;
    width: calc(100% - 16px);
    max-height: 50vh;
  }
  .side-panel.collapsed {
    width: 40px;
    height: 40px;
  }
}

/* 滚动条 */
.chat-messages::-webkit-scrollbar { width: 6px; }
.chat-messages::-webkit-scrollbar-thumb { background: #dcdfe6; border-radius: 3px; }
.chat-messages::-webkit-scrollbar-thumb:hover { background: #c0c4cc; }

/* ==================== Tutor Mode 教学模式选择 ==================== */
.tutor-mode-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 0;
  margin-bottom: 12px;
  border-bottom: 1px solid #e4e7ed;
}

.mode-label {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #606266;
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
}

.mode-chips {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  flex: 1;
}

.mode-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  border-radius: 20px;
  background: #f5f7fa;
  color: #606266;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.25s ease;
  border: 2px solid transparent;
}

.mode-chip:hover {
  background: #e8f4fd;
  color: #409eff;
}

.mode-chip.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  border-color: transparent;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.35);
}

.mode-chip .el-icon {
  font-size: 16px;
}

/* ==================== 多模态上传对话框 ==================== */
.multimodal-upload-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.multimodal-preview {
  display: flex;
  justify-content: center;
  padding: 16px;
  background: #f9fafb;
  border-radius: 8px;
  border: 1px dashed #dcdfe6;
}

.multimodal-options {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.multimodal-options .el-form-item {
  margin-bottom: 12px;
}

.multimodal-options .el-form-item:last-child {
  margin-bottom: 0;
}

/* ==================== 角色扮演配置对话框 ==================== */
.form-hint {
  display: block;
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}

/* ==================== 工具栏优化 ==================== */
.toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
