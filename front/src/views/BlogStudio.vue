<template>
  <div class="blog-studio">
    <!-- 顶部标题区 + Brief 卡片 -->
    <div class="studio-header">
      <div class="header-main">
        <div class="header-left">
          <h1 class="studio-title">
            <el-icon class="title-icon"><Edit /></el-icon>
            博客工作台
          </h1>
          <p class="studio-subtitle">AI驱动的智能写作 · 块编辑器 · 可溯源引用 · 多Agent协作</p>
        </div>
        <div class="header-right">
          <el-button-group>
            <el-button :type="writeStrategy === 'fast'" @click="writeStrategy = 'fast'" size="small">
              <el-icon><Lightning /></el-icon> 快速成稿
            </el-button>
            <el-button :type="writeStrategy === 'rigorous' ? 'primary' : ''" @click="writeStrategy = 'rigorous'" size="small">
              <el-icon><Search /></el-icon> 严谨写作
            </el-button>
            <el-button :type="writeStrategy === 'teaching' ? 'success' : ''" @click="writeStrategy = 'teaching'" size="small">
              <el-icon><Reading /></el-icon> 教学风格
            </el-button>
          </el-button-group>

          <!-- 保存状态指示器 -->
          <div class="save-status" v-if="currentBlog">
            <el-tooltip :content="getSaveStatusTooltip()">
              <span :class="['status-indicator', saveStatus]">
                <el-icon v-if="saveStatus === 'saving'" class="is-loading"><Loading /></el-icon>
                <el-icon v-else-if="saveStatus === 'saved'"><CircleCheck /></el-icon>
                <el-icon v-else-if="saveStatus === 'unsaved'"><Warning /></el-icon>
                <el-icon v-else><Document /></el-icon>
                <span class="status-text">{{ getSaveStatusText() }}</span>
              </span>
            </el-tooltip>
          </div>

          <!-- 保存按钮组 -->
          <el-button-group v-if="currentBlog">
            <el-button type="success" @click="saveBlog" :loading="saving" :disabled="saveStatus === 'saved'">
              <el-icon><FolderChecked /></el-icon> 保存
            </el-button>
            <el-dropdown @command="handleSaveCommand">
              <el-button type="success">
                <el-icon><ArrowDown /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="saveAs"><el-icon><DocumentCopy /></el-icon> 另存为</el-dropdown-item>
                  <el-dropdown-item command="snapshot"><el-icon><Camera /></el-icon> 创建快照</el-dropdown-item>
                  <el-dropdown-item command="export" divided><el-icon><Download /></el-icon> 导出</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </el-button-group>

          <el-button type="primary" @click="showBriefDialog = true">
            <el-icon><Plus /></el-icon> 新建博客
          </el-button>
        </div>
      </div>

      <!-- Brief 卡片（当有活跃博客时显示） -->
      <div v-if="currentBlog" class="brief-card">
        <div class="brief-item">
          <span class="brief-label">受众</span>
          <el-tag size="small">{{ getAudienceLabel(currentBlog.brief?.audience) }}</el-tag>
        </div>
        <div class="brief-item">
          <span class="brief-label">语气</span>
          <el-tag size="small" type="success">{{ getToneLabel(currentBlog.brief?.tone) }}</el-tag>
        </div>
        <div class="brief-item">
          <span class="brief-label">字数</span>
          <el-tag size="small" type="info">{{ currentBlog.brief?.wordCount || '不限' }}</el-tag>
        </div>
        <div class="brief-item">
          <span class="brief-label">渠道</span>
          <el-tag size="small" type="warning">{{ currentBlog.brief?.channel || '通用' }}</el-tag>
        </div>
        <el-button size="small" text @click="showBriefDialog = true">
          <el-icon><Setting /></el-icon> 修改Brief
        </el-button>
      </div>
    </div>

    <!-- 三栏主内容区 -->
    <div class="studio-content">
      <!-- 左侧：资料与来源面板 (Evidence Rail) -->
      <div class="sources-panel" :class="{ collapsed: sourcesPanelCollapsed }">
        <div class="panel-toggle" @click="sourcesPanelCollapsed = !sourcesPanelCollapsed">
          <el-icon><DArrowLeft v-if="!sourcesPanelCollapsed" /><DArrowRight v-else /></el-icon>
        </div>

        <div v-show="!sourcesPanelCollapsed" class="panel-content">
          <div class="panel-header">
            <h3><el-icon><Document /></el-icon> 资料与引用</h3>
            <el-button size="small" text @click="searchSources">
              <el-icon><Search /></el-icon>
            </el-button>
          </div>

          <!-- 搜索框 -->
          <div class="source-search">
            <el-input v-model="sourceQuery" placeholder="搜索知识库..." size="small" @keyup.enter="searchSources">
              <template #append>
                <el-button @click="searchSources" :loading="searchingSource">
                  <el-icon><Search /></el-icon>
                </el-button>
              </template>
            </el-input>
          </div>

          <!-- 检索结果分组 -->
          <el-tabs v-model="sourceTab" class="source-tabs">
            <el-tab-pane label="语义匹配" name="semantic">
              <div class="source-list">
                <div v-if="searchingSource" class="source-loading">
                  <el-icon class="is-loading"><Loading /></el-icon>
                  <span>检索中...</span>
                </div>
                <el-empty v-else-if="semanticSources.length === 0" description="暂无检索结果" :image-size="60" />
                <div v-else>
                  <div v-for="(source, idx) in semanticSources" :key="'sem-' + idx" class="source-item" :class="{ cited: source.cited }">
                    <div class="source-header">
                      <el-tag size="small" :type="getScoreType(source.score)">
                        {{ (source.score * 100).toFixed(0) }}%
                      </el-tag>
                      <span class="source-title">{{ source.source }}</span>
                      <el-icon v-if="source.cited" class="cited-icon"><Check /></el-icon>
                    </div>
                    <div class="source-snippet">{{ source.snippet }}</div>
                    <div class="source-meta">
                      <span v-if="source.page">第{{ source.page }}页</span>
                      <el-button size="small" text type="primary" @click="insertCitation(source)">
                        <el-icon><Plus /></el-icon> 插入引用
                      </el-button>
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>
            <el-tab-pane label="关键词匹配" name="keyword">
              <div class="source-list">
                <el-empty v-if="keywordSources.length === 0" description="暂无关键词匹配" :image-size="60" />
                <div v-else>
                  <div v-for="(source, idx) in keywordSources" :key="'kw-' + idx" class="source-item">
                    <div class="source-header">
                      <el-tag size="small" type="info">关键词</el-tag>
                      <span class="source-title">{{ source.source }}</span>
                    </div>
                    <div class="source-snippet">{{ source.snippet }}</div>
                    <div class="source-meta">
                      <el-button size="small" text type="primary" @click="insertCitation(source)">
                        <el-icon><Plus /></el-icon> 插入引用
                      </el-button>
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>
            <!-- 外部文献Tab -->
            <el-tab-pane label="外部文献" name="external">
              <div class="external-papers-section">
                <!-- 外部论文搜索 -->
                <div class="paper-search-box">
                  <el-input
                    v-model="paperSearchQuery"
                    placeholder="搜索学术论文..."
                    size="small"
                    @keyup.enter="searchExternalPapers"
                  >
                    <template #append>
                      <el-button @click="searchExternalPapers" :loading="searchingPapers">
                        <el-icon><Search /></el-icon>
                      </el-button>
                    </template>
                  </el-input>
                  <div class="paper-search-options">
                    <el-checkbox-group v-model="paperSources" size="small">
                      <el-checkbox label="semantic_scholar">S2</el-checkbox>
                      <el-checkbox label="openalex">OpenAlex</el-checkbox>
                      <el-checkbox label="arxiv">arXiv</el-checkbox>
                    </el-checkbox-group>
                  </div>
                </div>

                <!-- 搜索结果 -->
                <div class="paper-results">
                  <div v-if="searchingPapers" class="source-loading">
                    <el-icon class="is-loading"><Loading /></el-icon>
                    <span>搜索学术数据库...</span>
                  </div>
                  <el-empty v-else-if="externalPapers.length === 0" description="搜索外部学术论文" :image-size="60" />
                  <div v-else class="paper-list">
                    <div v-for="(paper, idx) in externalPapers" :key="'paper-' + idx" class="paper-item" @click="showPaperDetail(paper)">
                      <div class="paper-title">{{ paper.title }}</div>
                      <div class="paper-authors">
                        {{ formatPaperAuthors(paper.author) }}
                      </div>
                      <div class="paper-meta">
                        <el-tag size="small" type="info">{{ paper.source }}</el-tag>
                        <span v-if="paper.issued">{{ getPaperYear(paper.issued) }}</span>
                        <span v-if="paper.citation_count" class="citation-count">
                          <el-icon><DataLine /></el-icon> {{ paper.citation_count }}
                        </span>
                        <el-tag v-if="paper.is_open_access" size="small" type="success">OA</el-tag>
                      </div>
                      <div class="paper-actions">
                        <el-button size="small" type="primary" text @click.stop="insertPaperCitation(paper)">
                          <el-icon><Plus /></el-icon> 引用
                        </el-button>
                        <el-button size="small" text @click.stop="addToLibrary(paper)">
                          <el-icon><FolderAdd /></el-icon> 收藏
                        </el-button>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>

          <!-- 已引用列表 -->
          <div class="cited-section">
            <div class="section-header">
              <h4><el-icon><Collection /></el-icon> 已引用 ({{ citedSources.length }})</h4>
            </div>
            <div class="cited-list">
              <div v-for="(cite, idx) in citedSources" :key="'cite-' + idx" class="cited-item">
                <span class="cite-number">[{{ idx + 1 }}]</span>
                <span class="cite-source">{{ cite.source }}</span>
                <el-button size="small" text type="danger" @click="removeCitation(idx)">
                  <el-icon><Delete /></el-icon>
                </el-button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 中间：块编辑器 (Block Editor) -->
      <div class="editor-panel">
        <!-- 大纲视图 -->
        <!-- 工具栏 -->
        <div class="editor-toolbar">
          <el-scrollbar class="toolbar-scrollbar">
            <div class="toolbar-buttons">
              <el-button size="small" @click="showOutlinePanel = !showOutlinePanel" :type="showOutlinePanel ? 'primary' : ''">
                <el-icon><List /></el-icon> 大纲
              </el-button>
              <el-button size="small" @click="generateOutline" :loading="generatingOutline" :disabled="!currentBlog">
                <el-icon><MagicStick /></el-icon> AI生成大纲
              </el-button>
              <el-button size="small" @click="togglePreviewMode" :type="previewMode ? 'success' : ''">
                <el-icon><View /></el-icon> {{ previewMode ? '编辑' : '预览' }}
              </el-button>
              <el-divider direction="vertical" />
              <!-- 论文模式工具栏 -->
              <el-button size="small" @click="togglePaperMode" :type="paperMode ? 'warning' : ''">
                <el-icon><Reading /></el-icon> 论文模式
              </el-button>
              <el-button v-if="paperMode" size="small" @click="showTocPanel = !showTocPanel" :type="showTocPanel ? 'primary' : ''">
                <el-icon><Menu /></el-icon> 目录
              </el-button>
              <el-button v-if="paperMode" size="small" @click="showIssuesPanel = !showIssuesPanel" :type="showIssuesPanel ? 'danger' : ''">
                <el-icon><Warning /></el-icon> 问题 ({{ documentIssues.length }})
              </el-button>
              <el-button v-if="paperMode" size="small" @click="runDocumentReview" :loading="reviewingDocument" type="primary">
                <el-icon><Checked /></el-icon> AI审阅
              </el-button>
              <el-button v-if="paperMode" size="small" @click="showReviewDialog = true" type="success">
                <el-icon><Star /></el-icon> AI审稿
              </el-button>
            </div>
          </el-scrollbar>

          <!-- 论文模式搜索栏 -->
          <div v-if="paperMode" class="paper-search-bar">
            <el-input
              v-model="documentSearch"
              placeholder="搜索文档内容..."
              size="small"
              clearable
              @input="searchInDocument"
              @keyup.enter="navigateSearchResult(1)"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
              <template #append>
                <span v-if="searchResults.length > 0" class="search-count">
                  {{ searchHighlightIndex + 1 }}/{{ searchResults.length }}
                </span>
                <el-button-group size="small">
                  <el-button @click="navigateSearchResult(-1)" :disabled="searchResults.length === 0">
                    <el-icon><ArrowUp /></el-icon>
                  </el-button>
                  <el-button @click="navigateSearchResult(1)" :disabled="searchResults.length === 0">
                    <el-icon><ArrowDown /></el-icon>
                  </el-button>
                </el-button-group>
              </template>
            </el-input>
          </div>
        </div>

        <!-- 浮动大纲面板（可拖动） -->
        <div
          v-if="showOutlinePanel"
          class="floating-outline-panel"
          :style="{ left: outlinePanelPos.x + 'px', top: outlinePanelPos.y + 'px' }"
        >
          <div class="outline-panel-header" @mousedown="startDragOutlinePanel">
            <h4><el-icon><List /></el-icon> 文档大纲</h4>
            <el-button size="small" text @click="showOutlinePanel = false">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
          <div class="outline-panel-content">
            <el-tree
              ref="outlineTreeRef"
              :data="outlineData"
              :props="{ label: 'title', children: 'children' }"
              draggable
              default-expand-all
              node-key="id"
              @node-drop="handleOutlineDrop"
            >
              <template #default="{ node, data }">
                <div class="outline-node">
                  <span class="node-title" v-if="!data.editing">{{ data.title }}</span>
                  <el-input
                    v-else
                    v-model="data.title"
                    size="small"
                    @blur="data.editing = false"
                    @keyup.enter="data.editing = false"
                    autofocus
                  />
                  <div class="node-actions" v-if="outlineEditMode">
                    <el-button size="small" text @click.stop="editOutlineNode(data)">
                      <el-icon><Edit /></el-icon>
                    </el-button>
                    <el-button size="small" text @click.stop="addOutlineChild(data)">
                      <el-icon><Plus /></el-icon>
                    </el-button>
                    <el-button size="small" text type="danger" @click.stop="deleteOutlineNode(node, data)">
                      <el-icon><Delete /></el-icon>
                    </el-button>
                  </div>
                  <div class="node-stats" v-else>
                    <el-tooltip :content="`引用覆盖: ${data.citationCount || 0}`">
                      <el-tag size="small" :type="data.citationCount > 0 ? 'success' : 'info'">
                        {{ data.citationCount || 0 }} 引用
                      </el-tag>
                    </el-tooltip>
                    <el-icon v-if="data.locked" class="lock-icon"><Lock /></el-icon>
                  </div>
                </div>
              </template>
            </el-tree>

            <!-- 大纲操作按钮 -->
            <div class="outline-actions" v-if="outlineData.length > 0">
              <el-button size="small" @click="toggleOutlineEditMode" :type="outlineEditMode ? 'warning' : ''">
                <el-icon><Edit /></el-icon> {{ outlineEditMode ? '完成编辑' : '修改大纲' }}
              </el-button>
              <el-dropdown trigger="click" @command="handleOutlineApply">
                <el-button size="small" type="primary" :disabled="outlineEditMode">
                  <el-icon><Check /></el-icon> 应用大纲 <el-icon class="el-icon--right"><ArrowDown /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="toBlocks">
                      <el-icon><Document /></el-icon> 生成正文骨架
                    </el-dropdown-item>
                    <el-dropdown-item command="toBlocksWithDraft">
                      <el-icon><MagicStick /></el-icon> 生成正文并填充内容
                    </el-dropdown-item>
                    <el-dropdown-item command="toAiChat" divided>
                      <el-icon><ChatDotRound /></el-icon> 发送到AI对话
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
            <el-empty v-else description="暂无大纲，点击「AI生成大纲」创建" :image-size="60" />
          </div>
        </div>

        <!-- 论文模式：浮动目录面板 -->
        <div v-if="paperMode && showTocPanel" class="floating-toc-panel">
          <div class="toc-header">
            <h4><el-icon><List /></el-icon> 文档目录</h4>
            <el-button size="small" text @click="showTocPanel = false">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
          <div class="toc-content">
            <div
              v-for="(item, idx) in tocItems"
              :key="idx"
              :class="['toc-item', `level-${item.level}`, { active: item.blockIndex === activeBlockIndex }]"
              @click="scrollToBlock(item.blockIndex)"
            >
              <span class="toc-number">{{ item.number }}</span>
              <span class="toc-title">{{ item.title }}</span>
              <el-tag v-if="item.issueCount > 0" size="small" type="danger">{{ item.issueCount }}</el-tag>
            </div>
          </div>
        </div>

        <!-- 论文模式：问题面板 -->
        <div v-if="paperMode && showIssuesPanel" class="floating-issues-panel">
          <div class="issues-header">
            <h4><el-icon><Warning /></el-icon> 文档问题 ({{ documentIssues.length }})</h4>
            <el-button size="small" text @click="showIssuesPanel = false">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
          <div class="issues-content">
            <el-empty v-if="documentIssues.length === 0" description="暂无问题，文档质量良好" :image-size="60" />
            <div v-else class="issues-list">
              <div
                v-for="(issue, idx) in documentIssues"
                :key="idx"
                :class="['issue-item', issue.severity]"
                @click="navigateToIssue(issue)"
              >
                <div class="issue-header">
                  <el-tag size="small" :type="getIssueSeverityType(issue.severity)">
                    {{ getIssueSeverityLabel(issue.severity) }}
                  </el-tag>
                  <el-tag size="small" type="info">{{ issue.category }}</el-tag>
                </div>
                <div class="issue-message">{{ issue.message }}</div>
                <div class="issue-location" v-if="issue.blockIndex >= 0">
                  <el-icon><Location /></el-icon>
                  <span>第 {{ issue.blockIndex + 1 }} 段</span>
                </div>
                <div class="issue-suggestion" v-if="issue.suggestion">
                  <el-icon><Sunny /></el-icon>
                  <span>{{ issue.suggestion }}</span>
                </div>
                <div class="issue-actions">
                  <el-button size="small" text type="primary" @click.stop="autoFixIssue(issue, idx)">
                    <el-icon><MagicStick /></el-icon> 自动修复
                  </el-button>
                  <el-button size="small" text @click.stop="dismissIssue(idx)">
                    <el-icon><Close /></el-icon> 忽略
                  </el-button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 编辑器主体 -->
        <div class="editor-main">
          <div v-if="!currentBlog" class="editor-empty">
            <el-icon class="empty-icon"><Edit /></el-icon>
            <h3>开始创作</h3>
            <p>点击"新建博客"开始智能写作</p>
            <el-button type="primary" @click="showBriefDialog = true">
              <el-icon><Plus /></el-icon> 新建博客
            </el-button>
          </div>

          <template v-else>
            <!-- 标题编辑 -->
            <div class="title-editor">
              <el-input
                v-model="currentBlog.title"
                placeholder="输入博客标题..."
                class="title-input"
                :disabled="previewMode"
              />
              <el-button size="small" text @click="generateTitle" :loading="generatingTitle">
                <el-icon><MagicStick /></el-icon> AI生成标题
              </el-button>
            </div>

            <!-- 摘要编辑 -->
            <div class="summary-editor">
              <el-input
                v-model="currentBlog.summary"
                type="textarea"
                :rows="2"
                placeholder="博客摘要（可选）..."
                :disabled="previewMode"
              />
            </div>

            <!-- 块编辑区域 -->
            <div class="blocks-container" v-if="!previewMode">
              <div
                v-for="(block, idx) in contentBlocks"
                :key="block.id"
                :class="['content-block-wrapper', { active: activeBlockIndex === idx }]"
              >
                <!-- Evidence Rail - 段落级证据条 -->
                <div class="evidence-rail" :class="getEvidenceRailClass(block, idx)">
                  <el-tooltip :content="getEvidenceTooltip(block, idx)" placement="left">
                    <div class="evidence-indicator" @click="handleEvidenceClick(block, idx)">
                      <el-icon v-if="getBlockCitationStatus(block, idx) === 'sufficient'"><CircleCheck /></el-icon>
                      <el-icon v-else-if="getBlockCitationStatus(block, idx) === 'needs_citation'"><Warning /></el-icon>
                      <el-icon v-else-if="getBlockCitationStatus(block, idx) === 'opinion'"><ChatDotRound /></el-icon>
                      <el-icon v-else><Document /></el-icon>
                      <span class="citation-count" v-if="block.citations && block.citations.length > 0">
                        {{ block.citations.length }}
                      </span>
                    </div>
                  </el-tooltip>
                </div>

                <!-- 块主体 -->
                <div
                  :class="['content-block', block.type, { 'no-citation': block.needsCitation }]"
                  @click="setActiveBlock(idx)"
                >
                <!-- 块工具栏 -->
                <div class="block-toolbar" v-show="activeBlockIndex === idx">
                  <el-button-group size="small">
                    <el-tooltip content="扩写">
                      <el-button @click="aiBlockActionWithPreview('expand', idx)" :loading="blockLoading === idx">
                        <el-icon><FullScreen /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip content="缩写">
                      <el-button @click="aiBlockActionWithPreview('condense', idx)" :loading="blockLoading === idx">
                        <el-icon><Minus /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip content="改写">
                      <el-button @click="aiBlockActionWithPreview('rewrite', idx)" :loading="blockLoading === idx">
                        <el-icon><RefreshRight /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip content="学术化">
                      <el-button @click="aiBlockActionWithPreview('academic', idx)" :loading="blockLoading === idx">
                        <el-icon><Reading /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip content="添加例子">
                      <el-button @click="aiBlockAction('example', idx)" :loading="blockLoading === idx">
                        <el-icon><Postcard /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip content="一键找引用">
                      <el-button @click="findCitationsForBlock(idx)" :loading="findingCitations === idx" type="primary">
                        <el-icon><Connection /></el-icon>
                      </el-button>
                    </el-tooltip>
                  </el-button-group>
                  <el-divider direction="vertical" />
                  <!-- Ask AI 入口 -->
                  <el-popover
                    :visible="showBlockAIPopover === idx"
                    placement="bottom"
                    :width="360"
                    trigger="click"
                  >
                    <template #reference>
                      <el-button size="small" type="success" @click="toggleBlockAIPopover(idx)">
                        <el-icon><MagicStick /></el-icon> Ask AI
                      </el-button>
                    </template>
                    <div class="block-ai-panel">
                      <div class="ai-panel-header">
                        <span>AI 助手</span>
                        <el-button size="small" text @click="showBlockAIPopover = -1">
                          <el-icon><Close /></el-icon>
                        </el-button>
                      </div>
                      <el-input
                        v-model="blockAIPrompt"
                        type="textarea"
                        :rows="3"
                        placeholder="对这段内容有什么要求？如：更简洁、更学术、添加数据支撑..."
                      />
                      <div class="ai-panel-context">
                        <el-tag size="small">{{ block.type }}</el-tag>
                        <el-tag size="small" type="info">{{ block.content?.length || 0 }} 字</el-tag>
                        <el-tag size="small" type="success" v-if="block.citations?.length">{{ block.citations.length }} 引用</el-tag>
                      </div>
                      <div class="ai-panel-actions">
                        <el-button size="small" @click="showBlockAIPopover = -1">取消</el-button>
                        <el-button size="small" type="primary" @click="executeBlockAI(idx)" :loading="blockAILoading">
                          <el-icon><MagicStick /></el-icon> 生成方案
                        </el-button>
                      </div>
                    </div>
                  </el-popover>
                  <el-divider direction="vertical" />
                  <!-- 移动按钮 -->
                  <el-tooltip content="上移">
                    <el-button size="small" text @click="moveBlockUp(idx)" :disabled="idx === 0">
                      <el-icon><Top /></el-icon>
                    </el-button>
                  </el-tooltip>
                  <el-tooltip content="下移">
                    <el-button size="small" text @click="moveBlockDown(idx)" :disabled="idx === contentBlocks.length - 1">
                      <el-icon><Bottom /></el-icon>
                    </el-button>
                  </el-tooltip>
                  <el-divider direction="vertical" />
                  <el-button size="small" type="danger" text @click="deleteBlock(idx)">
                    <el-icon><Delete /></el-icon>
                  </el-button>
                </div>

                <!-- 待应用方案卡片 -->
                <div v-if="pendingAction && pendingAction.targetBlockId === block.id" class="pending-action-card">
                  <div class="action-header">
                    <el-icon><MagicStick /></el-icon>
                    <span>{{ pendingAction.metadata?.description || 'AI 修改方案' }}</span>
                  </div>
                  <div class="action-diff" v-if="pendingAction.diff">
                    <div class="diff-section original">
                      <div class="diff-label">原文</div>
                      <div class="diff-content">{{ pendingAction.diff.original?.slice(0, 200) }}{{ pendingAction.diff.original?.length > 200 ? '...' : '' }}</div>
                    </div>
                    <div class="diff-section modified">
                      <div class="diff-label">修改后</div>
                      <div class="diff-content">{{ pendingAction.diff.modified?.slice(0, 200) }}{{ pendingAction.diff.modified?.length > 200 ? '...' : '' }}</div>
                    </div>
                  </div>
                  <div class="action-buttons">
                    <el-button size="small" type="success" @click="applyPendingAction">
                      <el-icon><Check /></el-icon> 应用
                    </el-button>
                    <el-button size="small" @click="editPendingAction">
                      <el-icon><Edit /></el-icon> 编辑后应用
                    </el-button>
                    <el-button size="small" type="danger" text @click="discardPendingAction">
                      <el-icon><Close /></el-icon> 放弃
                    </el-button>
                  </div>
                </div>

                <!-- 无引用警告 -->
                <div v-if="block.needsCitation" class="citation-warning">
                  <el-icon><Warning /></el-icon>
                  <span>此段落包含具体结论，建议添加引用</span>
                  <el-button size="small" text type="primary" @click="searchForBlock(idx)">
                    <el-icon><Search /></el-icon> 搜索来源
                  </el-button>
                </div>

                <!-- 块内容 -->
                <div class="block-content">
                  <el-input
                    v-if="block.type === 'heading'"
                    v-model="block.content"
                    :placeholder="'标题 ' + (block.level || 2)"
                    :class="'heading-' + (block.level || 2)"
                  />
                  <el-input
                    v-else-if="block.type === 'paragraph'"
                    v-model="block.content"
                    type="textarea"
                    :autosize="{ minRows: 2, maxRows: 10 }"
                    placeholder="输入段落内容..."
                  />
                  <el-input
                    v-else-if="block.type === 'code'"
                    v-model="block.content"
                    type="textarea"
                    :autosize="{ minRows: 3, maxRows: 20 }"
                    placeholder="输入代码..."
                    class="code-block"
                  />
                  <div v-else-if="block.type === 'quote'" class="quote-block">
                    <el-input v-model="block.content" type="textarea" :autosize="{ minRows: 2 }" placeholder="引用内容..." />
                  </div>
                  <div v-else-if="block.type === 'list'" class="list-block">
                    <el-input v-model="block.content" type="textarea" :autosize="{ minRows: 2 }" placeholder="列表项（每行一项）..." />
                  </div>
                  <!-- 数据表格块 -->
                  <div v-else-if="block.type === 'data'" class="data-block">
                    <div class="data-block-header">
                      <el-input v-model="block.title" placeholder="表格标题" size="small" style="width: 200px" />
                      <el-button-group size="small">
                        <el-button @click="parseDataFromCSV(idx)">
                          <el-icon><Upload /></el-icon> 导入CSV
                        </el-button>
                        <el-button type="primary" @click="generateChartFromData(idx)">
                          <el-icon><TrendCharts /></el-icon> 生成图表
                        </el-button>
                      </el-button-group>
                    </div>
                    <el-input
                      v-model="block.content"
                      type="textarea"
                      :autosize="{ minRows: 4, maxRows: 15 }"
                      placeholder="输入CSV格式数据，如：&#10;名称,数值,占比&#10;项目A,100,30%&#10;项目B,200,50%&#10;项目C,80,20%"
                      class="data-input"
                    />
                    <!-- 数据预览表格 -->
                    <div v-if="block.parsedData && block.parsedData.length > 0" class="data-preview">
                      <el-table :data="block.parsedData" size="small" border stripe max-height="200">
                        <el-table-column
                          v-for="(col, colIdx) in getDataColumns(block)"
                          :key="colIdx"
                          :prop="col"
                          :label="col"
                          min-width="80"
                        />
                      </el-table>
                    </div>
                  </div>
                  <!-- 图表块 -->
                  <div v-else-if="block.type === 'chart'" class="chart-block">
                    <div class="chart-block-header">
                      <el-input v-model="block.title" placeholder="图表标题" size="small" style="width: 200px" />
                      <el-select v-model="block.chartType" size="small" style="width: 120px" @change="updateChartType(idx)">
                        <el-option label="柱状图" value="bar" />
                        <el-option label="折线图" value="line" />
                        <el-option label="饼图" value="pie" />
                        <el-option label="散点图" value="scatter" />
                        <el-option label="雷达图" value="radar" />
                      </el-select>
                      <el-button size="small" @click="editChartConfig(idx)">
                        <el-icon><Setting /></el-icon> 配置
                      </el-button>
                      <el-button size="small" type="primary" @click="aiOptimizeChart(idx)" :loading="chartLoading === idx">
                        <el-icon><MagicStick /></el-icon> AI优化
                      </el-button>
                    </div>
                    <div class="chart-container" :ref="el => setChartRef(el, idx)"></div>
                    <div class="chart-description" v-if="block.description">
                      <el-input v-model="block.description" type="textarea" :rows="2" placeholder="图表说明..." />
                    </div>
                  </div>
                </div>

                <!-- 块脚注 - 带 Citation Card 悬浮 -->
                <div v-if="block.citations && block.citations.length > 0" class="block-citations">
                  <el-popover
                    v-for="(cite, cIdx) in block.citations"
                    :key="cIdx"
                    placement="top"
                    :width="320"
                    trigger="hover"
                    :show-after="300"
                  >
                    <template #reference>
                      <span class="citation-ref" @click="showCitationDetail(cite)">
                        [{{ getCitationIndex(cite) }}]
                      </span>
                    </template>
                    <!-- Citation Card 悬浮内容 -->
                    <div class="citation-card">
                      <div class="citation-card-header">
                        <el-tag size="small" :type="cite.type === 'external' ? 'primary' : 'success'">
                          {{ cite.type === 'external' ? '外部论文' : '知识库' }}
                        </el-tag>
                        <span class="citation-number">[{{ getCitationIndex(cite) }}]</span>
                      </div>
                      <div class="citation-card-title">{{ cite.source || cite.paper?.title }}</div>
                      <div v-if="cite.paper?.author" class="citation-card-authors">
                        {{ formatCiteAuthors(cite.paper.author) }}
                      </div>
                      <div v-if="cite.paper?.issued" class="citation-card-year">
                        {{ getCiteYear(cite.paper.issued) }}
                      </div>
                      <div class="citation-card-snippet">{{ cite.snippet?.slice(0, 150) }}...</div>
                      <div class="citation-card-footer">
                        <el-button size="small" text type="primary" @click="showCitationDetail(cite)">
                          <el-icon><View /></el-icon> 详情
                        </el-button>
                        <el-button size="small" text type="danger" @click="removeCitationFromBlock(block, cIdx)">
                          <el-icon><Delete /></el-icon> 移除
                        </el-button>
                      </div>
                    </div>
                  </el-popover>
                </div>
                </div><!-- 关闭 content-block -->
              </div><!-- 关闭 content-block-wrapper -->

              <!-- 添加块按钮 -->
              <div class="add-block-bar">
                <el-dropdown @command="addBlock">
                  <el-button type="primary" plain>
                    <el-icon><Plus /></el-icon> 添加块
                  </el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item command="paragraph"><el-icon><Document /></el-icon> 段落</el-dropdown-item>
                      <el-dropdown-item command="heading"><el-icon><Tickets /></el-icon> 标题</el-dropdown-item>
                      <el-dropdown-item command="code"><el-icon><Monitor /></el-icon> 代码</el-dropdown-item>
                      <el-dropdown-item command="quote"><el-icon><ChatLineSquare /></el-icon> 引用</el-dropdown-item>
                      <el-dropdown-item command="list"><el-icon><List /></el-icon> 列表</el-dropdown-item>
                      <el-dropdown-item divided command="data"><el-icon><DataLine /></el-icon> 数据表格</el-dropdown-item>
                      <el-dropdown-item command="chart"><el-icon><TrendCharts /></el-icon> 图表</el-dropdown-item>
                      <el-dropdown-item divided command="ai"><el-icon><MagicStick /></el-icon> AI生成段落</el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>

                <!-- /ai 命令输入 -->
                <el-input
                  v-model="aiCommand"
                  placeholder="输入 /ai 命令生成内容..."
                  class="ai-command-input"
                  @keyup.enter="executeAiCommand"
                >
                  <template #prefix><span class="ai-prefix">/ai</span></template>
                </el-input>
              </div>
            </div>

            <!-- 预览模式 -->
            <div v-else class="preview-container">
              <div class="markdown-preview" v-html="renderMarkdown(getFullContent())"></div>
            </div>

            <!-- 文末 References 区 -->
            <div v-if="currentBlog && citedSources.length > 0" class="references-section">
              <div class="references-header">
                <h3><el-icon><Collection /></el-icon> 参考文献 ({{ citedSources.length }})</h3>
                <div class="references-actions">
                  <el-select v-model="citationStyle" size="small" style="width: 140px" @change="formatAllCitations">
                    <el-option label="GB/T 7714" value="gbt7714" />
                    <el-option label="APA 7th" value="apa" />
                    <el-option label="IEEE" value="ieee" />
                    <el-option label="BibTeX" value="bibtex" />
                  </el-select>
                  <el-button-group size="small">
                    <el-tooltip content="复制参考文献">
                      <el-button @click="copyReferences">
                        <el-icon><CopyDocument /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip content="导出BibTeX">
                      <el-button @click="exportBibtex">
                        <el-icon><Download /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip content="分析引用状态">
                      <el-button @click="analyzeAllBlocksCitation" :loading="analyzingBlocks">
                        <el-icon><TrendCharts /></el-icon>
                      </el-button>
                    </el-tooltip>
                  </el-button-group>
                </div>
              </div>
              <div class="references-list">
                <div v-for="(cite, idx) in citedSources" :key="'ref-' + idx" class="reference-item">
                  <span class="ref-number">[{{ idx + 1 }}]</span>
                  <span class="ref-content">{{ getFormattedCitation(cite) }}</span>
                  <div class="ref-actions">
                    <el-button size="small" text type="primary" @click="showCitationDetail(cite)">
                      <el-icon><View /></el-icon>
                    </el-button>
                    <el-button size="small" text type="danger" @click="removeGlobalCitation(idx)">
                      <el-icon><Delete /></el-icon>
                    </el-button>
                  </div>
                </div>
              </div>
            </div>
          </template>
        </div>
      </div>

      <!-- 右侧：AI驾驶舱 (Agent Panel) -->
      <div class="agent-panel" :class="{ collapsed: agentPanelCollapsed }">
        <div class="panel-toggle" @click="agentPanelCollapsed = !agentPanelCollapsed">
          <el-icon><DArrowRight v-if="!agentPanelCollapsed" /><DArrowLeft v-else /></el-icon>
        </div>

        <div v-show="!agentPanelCollapsed" class="panel-content">
          <el-tabs v-model="agentTab" stretch>
            <!-- AI助手 -->
            <el-tab-pane label="AI助手" name="assistant">
              <div class="assistant-section">
                <!-- 快捷操作 -->
                <div class="quick-actions">
                  <h4>快捷操作</h4>
                  <div class="action-grid">
                    <el-button size="small" @click="aiAction('outline')" :loading="aiLoading === 'outline'">
                      <el-icon><List /></el-icon> 生成大纲
                    </el-button>
                    <el-button size="small" @click="aiAction('draft')" :loading="aiLoading === 'draft'">
                      <el-icon><Document /></el-icon> 生成草稿
                    </el-button>
                    <el-button size="small" @click="aiAction('polish')" :loading="aiLoading === 'polish'">
                      <el-icon><MagicStick /></el-icon> 润色全文
                    </el-button>
                    <el-button size="small" @click="aiAction('seo')" :loading="aiLoading === 'seo'">
                      <el-icon><TrendCharts /></el-icon> SEO优化
                    </el-button>
                    <el-button size="small" @click="aiAction('summary')" :loading="aiLoading === 'summary'">
                      <el-icon><Tickets /></el-icon> 生成摘要
                    </el-button>
                    <el-button size="small" @click="aiAction('examples')" :loading="aiLoading === 'examples'">
                      <el-icon><Postcard /></el-icon> 补充例子
                    </el-button>
                  </div>
                </div>

                <!-- AI对话 -->
                <div class="ai-chat">
                  <h4>AI对话</h4>
                  <!-- 生成内容块模式开关 -->
                  <div class="ai-chat-options">
                    <el-checkbox v-model="generateBlocksMode" size="small">
                      <el-icon><DocumentAdd /></el-icon> 生成内容块
                    </el-checkbox>
                    <el-tooltip content="开启后，AI将生成可直接应用到编辑器的结构化内容块" placement="top">
                      <el-icon class="help-icon"><QuestionFilled /></el-icon>
                    </el-tooltip>
                  </div>
                  <div class="chat-messages">
                    <div v-for="(msg, idx) in aiMessages" :key="idx" :class="['chat-msg', msg.role]">
                      <div class="msg-content">{{ msg.content }}</div>
                      <!-- 如果消息包含可应用的内容块，显示应用按钮 -->
                      <div v-if="msg.blocks && msg.blocks.length > 0" class="msg-blocks-actions">
                        <div class="blocks-preview">
                          <el-tag size="small" type="success">
                            <el-icon><Document /></el-icon> {{ msg.blocks.length }} 个内容块
                          </el-tag>
                        </div>
                        <div class="blocks-buttons">
                          <el-button size="small" type="primary" @click="applyBlocksToEditor(msg.blocks, 'append')">
                            <el-icon><Bottom /></el-icon> 追加到正文
                          </el-button>
                          <el-button size="small" type="warning" @click="applyBlocksToEditor(msg.blocks, 'replace')">
                            <el-icon><RefreshRight /></el-icon> 替换正文
                          </el-button>
                        </div>
                      </div>
                    </div>
                  </div>
                  <div class="chat-input">
                    <el-input v-model="aiChatInput" :placeholder="generateBlocksMode ? '描述你想生成的内容...' : '问AI任何问题...'" @keyup.enter="sendAiChat">
                      <template #append>
                        <el-button @click="sendAiChat" :loading="aiChatLoading">
                          <el-icon><Promotion /></el-icon>
                        </el-button>
                      </template>
                    </el-input>
                  </div>
                </div>
              </div>
            </el-tab-pane>

            <!-- 质量面板 -->
            <el-tab-pane label="质量" name="quality">
              <div class="quality-section">
                <h4>文章质量评估</h4>
                <!-- 质量雷达图 -->
                <div class="quality-chart" ref="qualityChartRef"></div>

                <!-- 质量指标 -->
                <div class="quality-metrics">
                  <div class="metric-item">
                    <span class="metric-label">结构完整性</span>
                    <el-progress :percentage="qualityMetrics.structure" :color="getProgressColor(qualityMetrics.structure)" />
                  </div>
                  <div class="metric-item">
                    <span class="metric-label">可读性</span>
                    <el-progress :percentage="qualityMetrics.readability" :color="getProgressColor(qualityMetrics.readability)" />
                  </div>
                  <div class="metric-item">
                    <span class="metric-label">引用覆盖</span>
                    <el-progress :percentage="qualityMetrics.citations" :color="getProgressColor(qualityMetrics.citations)" />
                  </div>
                  <div class="metric-item">
                    <span class="metric-label">术语解释</span>
                    <el-progress :percentage="qualityMetrics.terminology" :color="getProgressColor(qualityMetrics.terminology)" />
                  </div>
                </div>

                <!-- 引用质量详情 -->
                <div class="citation-quality-section">
                  <h4><el-icon><Connection /></el-icon> 引用质量分析</h4>

                  <!-- 引用覆盖率仪表盘 -->
                  <div class="coverage-dashboard">
                    <div class="coverage-gauge">
                      <el-progress
                        type="dashboard"
                        :percentage="getCitationCoverageRate()"
                        :color="getCoverageColor"
                        :width="100"
                      >
                        <template #default="{ percentage }">
                          <span class="coverage-value">{{ percentage }}%</span>
                          <span class="coverage-label">覆盖率</span>
                        </template>
                      </el-progress>
                    </div>
                    <div class="coverage-details">
                      <div class="coverage-item">
                        <el-icon class="coverage-icon sufficient"><CircleCheck /></el-icon>
                        <span>引用充足: {{ getSufficientParagraphCount() }}</span>
                      </div>
                      <div class="coverage-item">
                        <el-icon class="coverage-icon warning"><Warning /></el-icon>
                        <span>需要引用: {{ getNeedsCitationCount() }}</span>
                      </div>
                      <div class="coverage-item">
                        <el-icon class="coverage-icon opinion"><ChatDotRound /></el-icon>
                        <span>观点段落: {{ getOpinionParagraphCount() }}</span>
                      </div>
                    </div>
                  </div>

                  <div class="citation-stats">
                    <div class="stat-card">
                      <div class="stat-value">{{ citedSources.length }}</div>
                      <div class="stat-label">总引用数</div>
                    </div>
                    <div class="stat-card">
                      <div class="stat-value">{{ getCitedParagraphCount() }}</div>
                      <div class="stat-label">已引用段落</div>
                    </div>
                    <div class="stat-card">
                      <div class="stat-value">{{ getUncitedClaimCount() }}</div>
                      <div class="stat-label">待引用声明</div>
                    </div>
                    <div class="stat-card">
                      <div class="stat-value">{{ getSourceDiversity() }}</div>
                      <div class="stat-label">来源多样性</div>
                    </div>
                  </div>

                  <!-- 引用来源分布 -->
                  <div class="source-distribution">
                    <div class="distribution-header">
                      <span>来源分布</span>
                      <el-button size="small" text @click="analyzeAllBlocksCitation" :loading="analyzingBlocks">
                        <el-icon><RefreshRight /></el-icon> 刷新分析
                      </el-button>
                    </div>
                    <div class="distribution-bars">
                      <div v-for="(count, source) in getSourceDistribution()" :key="source" class="distribution-item">
                        <span class="source-name">{{ source }}</span>
                        <el-progress
                          :percentage="Math.round(count / Math.max(citedSources.length, 1) * 100)"
                          :stroke-width="8"
                          :show-text="false"
                          :color="getSourceColor(source)"
                        />
                        <span class="source-count">{{ count }}</span>
                      </div>
                    </div>
                  </div>

                  <!-- 引用年份分布 -->
                  <div class="year-distribution">
                    <div class="distribution-header">
                      <span>年份分布</span>
                    </div>
                    <div class="year-tags">
                      <el-tag
                        v-for="(count, year) in getYearDistribution()"
                        :key="year"
                        size="small"
                        :type="getYearTagType(year)"
                      >
                        {{ year }}: {{ count }}篇
                      </el-tag>
                    </div>
                  </div>
                </div>

                <!-- 改进建议 -->
                <div class="suggestions">
                  <h4>改进建议</h4>
                  <div v-for="(sug, idx) in qualitySuggestions" :key="idx" class="suggestion-item">
                    <el-icon :class="sug.type"><Warning v-if="sug.type === 'warning'" /><InfoFilled v-else /></el-icon>
                    <span>{{ sug.text }}</span>
                  </div>
                </div>
              </div>
            </el-tab-pane>

            <!-- Agent时间线 -->
            <el-tab-pane label="执行轨迹" name="timeline">
              <div class="timeline-section">
                <h4>
                  <el-icon><List /></el-icon> LangGraph 执行轨迹
                </h4>
                <el-empty v-if="agentTimeline.length === 0" description="暂无执行记录" :image-size="60" />
                <el-timeline v-else>
                  <el-timeline-item
                    v-for="(step, idx) in agentTimeline"
                    :key="idx"
                    :type="getTimelineType(step.status)"
                    :hollow="step.status === 'pending'"
                    :timestamp="step.time"
                    placement="top"
                  >
                    <div class="timeline-step">
                      <div class="step-header">
                        <el-tag size="small" :type="getAgentTagType(step.agent)">{{ step.agent }}</el-tag>
                        <span class="step-action">{{ step.action }}</span>
                      </div>
                      <div class="step-detail">{{ step.detail }}</div>
                      <div v-if="step.result" class="step-result">
                        <el-icon><Check /></el-icon> {{ step.result }}
                      </div>
                    </div>
                  </el-timeline-item>
                </el-timeline>
              </div>
            </el-tab-pane>

            <!-- 版本历史 -->
            <el-tab-pane label="版本" name="versions">
              <div class="versions-section">
                <div class="versions-header">
                  <h4><el-icon><Clock /></el-icon> 版本历史</h4>
                  <el-button size="small" type="primary" @click="createSnapshot()">
                    <el-icon><Camera /></el-icon> 创建快照
                  </el-button>
                </div>

                <!-- 统计信息 -->
                <div class="version-stats" v-if="versionHistory.length > 0">
                  <div class="stat-item">
                    <span class="stat-value">{{ versionHistory.length }}</span>
                    <span class="stat-label">版本数</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-value">{{ getSnapshotCount() }}</span>
                    <span class="stat-label">快照</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-value">{{ getWordCount() }}</span>
                    <span class="stat-label">字数</span>
                  </div>
                </div>

                <el-empty v-if="versionHistory.length === 0" description="暂无版本记录" :image-size="60" />
                <div v-else class="version-list">
                  <div
                    v-for="(ver, idx) in versionHistory"
                    :key="idx"
                    :class="['version-item', { snapshot: ver.isSnapshot }]"
                    @click="previewVersion(ver)"
                  >
                    <div class="version-header">
                      <div class="version-info">
                        <el-icon v-if="ver.isSnapshot" class="snapshot-icon"><Camera /></el-icon>
                        <span class="version-time">{{ ver.time }}</span>
                        <span class="version-date" v-if="ver.date">{{ ver.date }}</span>
                      </div>
                      <el-tag size="small" :type="ver.isSnapshot ? 'warning' : ''">{{ ver.action }}</el-tag>
                    </div>
                    <div class="version-summary">
                      {{ ver.summary }}
                      <span v-if="ver.wordCount" class="word-count">· {{ ver.wordCount }}字</span>
                    </div>
                    <div class="version-actions">
                      <el-button size="small" text @click.stop="previewVersion(ver)">
                        <el-icon><View /></el-icon> 预览
                      </el-button>
                      <el-button size="small" text @click.stop="diffVersion(ver)">
                        <el-icon><Document /></el-icon> 对比
                      </el-button>
                      <el-button size="small" text type="warning" @click.stop="rollbackVersion(ver)">
                        <el-icon><RefreshLeft /></el-icon> 回滚
                      </el-button>
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </div>

    <!-- Brief 配置对话框 -->
    <el-dialog v-model="showBriefDialog" title="博客 Brief 配置" width="650px" :close-on-click-modal="false">
      <el-form :model="briefForm" label-width="100px" class="brief-form">
        <el-form-item label="内容来源">
          <el-radio-group v-model="briefForm.sourceType">
            <el-radio-button label="chat"><el-icon><ChatDotRound /></el-icon> 对话记录</el-radio-button>
            <el-radio-button label="document"><el-icon><Document /></el-icon> 文档</el-radio-button>
            <el-radio-button label="custom"><el-icon><Edit /></el-icon> 自定义</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item v-if="briefForm.sourceType === 'chat'" label="对话ID">
          <el-input v-model="briefForm.sourceId" placeholder="请输入对话会话ID" />
        </el-form-item>

        <el-form-item v-if="briefForm.sourceType === 'custom'" label="主题">
          <el-input v-model="briefForm.topic" placeholder="请输入博客主题" />
        </el-form-item>

        <el-divider>受众与风格</el-divider>

        <el-form-item label="目标受众">
          <el-select v-model="briefForm.audience" style="width: 100%">
            <el-option label="小白入门 - 零基础友好" value="beginner" />
            <el-option label="进阶读者 - 有一定基础" value="intermediate" />
            <el-option label="专家级 - 深度技术内容" value="expert" />
          </el-select>
        </el-form-item>

        <el-form-item label="语气风格">
          <el-select v-model="briefForm.tone" style="width: 100%">
            <el-option label="严肃专业 - 学术论文风格" value="formal" />
            <el-option label="轻松友好 - 博客聊天风格" value="casual" />
            <el-option label="教程式 - 步骤清晰" value="tutorial" />
          </el-select>
        </el-form-item>

        <el-form-item label="目标字数">
          <el-slider v-model="briefForm.wordCount" :min="500" :max="5000" :step="500" show-stops :marks="wordCountMarks" />
        </el-form-item>

        <el-form-item label="发布渠道">
          <el-select v-model="briefForm.channel" style="width: 100%">
            <el-option label="通用 - 适合多平台" value="general" />
            <el-option label="掘金 - 技术社区风格" value="juejin" />
            <el-option label="公众号 - 微信阅读风格" value="wechat" />
            <el-option label="知乎 - 问答深度风格" value="zhihu" />
          </el-select>
        </el-form-item>

        <el-divider>内容约束</el-divider>

        <el-form-item label="必须覆盖">
          <el-input v-model="briefForm.mustInclude" type="textarea" :rows="2" placeholder="必须包含的知识点，用逗号分隔" />
        </el-form-item>

        <el-form-item label="禁止出现">
          <el-input v-model="briefForm.mustExclude" type="textarea" :rows="2" placeholder="禁止出现的内容，用逗号分隔" />
        </el-form-item>

        <el-form-item label="引用要求">
          <el-radio-group v-model="briefForm.citationRequired">
            <el-radio :label="true">必须带来源引用</el-radio>
            <el-radio :label="false">允许无来源观点</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showBriefDialog = false">取消</el-button>
        <el-button type="primary" @click="createBlogFromBrief" :loading="creatingBlog">
          <el-icon><MagicStick /></el-icon> 开始创作
        </el-button>
      </template>
    </el-dialog>

    <!-- 语气选择器弹窗 -->
    <el-popover v-model:visible="showTonePopover" placement="top" :width="200" trigger="click">
      <div class="tone-selector">
        <el-button size="small" @click="changeTone('formal')">正式</el-button>
        <el-button size="small" @click="changeTone('casual')">轻松</el-button>
        <el-button size="small" @click="changeTone('humorous')">幽默</el-button>
        <el-button size="small" @click="changeTone('academic')">学术</el-button>
      </div>
    </el-popover>

    <!-- 版本对比对话框 -->
    <el-dialog v-model="showDiffDialog" title="版本对比" width="800px">
      <div class="diff-container">
        <div class="diff-panel old">
          <h4>旧版本</h4>
          <div class="diff-content" v-html="diffOldContent"></div>
        </div>
        <div class="diff-panel new">
          <h4>新版本</h4>
          <div class="diff-content" v-html="diffNewContent"></div>
        </div>
      </div>
    </el-dialog>

    <!-- 引用详情对话框 -->
    <el-dialog v-model="showCitationDialog" title="引用详情" width="500px">
      <div v-if="currentCitation" class="citation-detail">
        <div class="detail-item">
          <span class="label">来源:</span>
          <span class="value">{{ currentCitation.source }}</span>
        </div>
        <div class="detail-item">
          <span class="label">页码:</span>
          <span class="value">{{ currentCitation.page || '未知' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">相关度:</span>
          <el-progress :percentage="(currentCitation.score || 0) * 100" />
        </div>
        <div class="detail-item">
          <span class="label">内容片段:</span>
          <div class="snippet">{{ currentCitation.snippet }}</div>
        </div>
      </div>
    </el-dialog>

    <!-- 大纲应用对话框 -->
    <el-dialog v-model="showApplyOutlineDialog" title="应用大纲到正文" width="600px">
      <div class="apply-outline-dialog">
        <el-alert type="info" :closable="false" show-icon>
          将根据大纲结构生成文章框架，每个大纲项将创建对应的标题和段落块。
        </el-alert>

        <div class="outline-preview">
          <h4>大纲预览</h4>
          <div class="preview-tree">
            <div v-for="(item, idx) in outlineData" :key="idx" class="preview-item level-1">
              <el-icon><Document /></el-icon>
              <span>{{ item.title }}</span>
              <div v-for="(child, cIdx) in item.children || []" :key="cIdx" class="preview-item level-2">
                <el-icon><Document /></el-icon>
                <span>{{ child.title }}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="apply-options">
          <el-checkbox v-model="applyOutlineOptions.generateDraft">
            <span>同时生成草稿内容</span>
            <el-tooltip content="AI 将为每个章节生成初始草稿内容">
              <el-icon class="info-icon"><InfoFilled /></el-icon>
            </el-tooltip>
          </el-checkbox>
          <el-checkbox v-model="applyOutlineOptions.clearExisting">
            <span>清空现有内容</span>
            <el-tooltip content="勾选后将清空当前所有内容块，否则在末尾追加">
              <el-icon class="info-icon"><InfoFilled /></el-icon>
            </el-tooltip>
          </el-checkbox>
        </div>

        <div class="estimated-result">
          <span>预计生成：</span>
          <el-tag>{{ getOutlineBlockCount() }} 个内容块</el-tag>
        </div>
      </div>

      <template #footer>
        <el-button @click="showApplyOutlineDialog = false">取消</el-button>
        <el-button type="primary" @click="applyOutlineToContent" :loading="applyingOutline">
          <el-icon><Check /></el-icon> 确认应用
        </el-button>
      </template>
    </el-dialog>

    <!-- 导出对话框 -->
    <el-dialog v-model="showExportDialog" title="导出文档" width="550px">
      <div class="export-dialog">
        <el-form :model="exportForm" label-width="100px">
          <el-form-item label="导出格式">
            <el-radio-group v-model="exportForm.format">
              <el-radio-button label="markdown">
                <el-icon><Document /></el-icon> Markdown
              </el-radio-button>
              <el-radio-button label="html">
                <el-icon><Monitor /></el-icon> HTML
              </el-radio-button>
              <el-radio-button label="word">
                <el-icon><Tickets /></el-icon> Word
              </el-radio-button>
              <el-radio-button label="latex">
                <el-icon><Reading /></el-icon> LaTeX
              </el-radio-button>
            </el-radio-group>
          </el-form-item>

          <el-form-item label="作者" v-if="exportForm.format === 'latex'">
            <el-input v-model="exportForm.author" placeholder="请输入作者姓名" />
          </el-form-item>

          <el-form-item label="LaTeX模板" v-if="exportForm.format === 'latex'">
            <el-select v-model="exportForm.latexTemplate" style="width: 100%">
              <el-option label="Article (标准文章)" value="article" />
              <el-option label="Report (报告)" value="report" />
              <el-option label="Book (书籍)" value="book" />
            </el-select>
          </el-form-item>

          <el-form-item label="引用格式">
            <el-select v-model="exportForm.citationStyle" style="width: 100%">
              <el-option label="GB/T 7714 (中国国标)" value="gbt7714" />
              <el-option label="APA 7th (美国心理学会)" value="apa" />
              <el-option label="IEEE (电气电子工程师学会)" value="ieee" />
            </el-select>
          </el-form-item>
        </el-form>

        <div class="export-preview">
          <h4>导出预览</h4>
          <div class="preview-info">
            <div class="info-item">
              <span class="label">标题:</span>
              <span class="value">{{ currentBlog?.title || '未命名文档' }}</span>
            </div>
            <div class="info-item">
              <span class="label">内容块:</span>
              <span class="value">{{ contentBlocks.length }} 个</span>
            </div>
            <div class="info-item">
              <span class="label">引用数:</span>
              <span class="value">{{ citedSources.length }} 个</span>
            </div>
            <div class="info-item">
              <span class="label">字数:</span>
              <span class="value">{{ getWordCount() }} 字</span>
            </div>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="showExportDialog = false">取消</el-button>
        <el-button type="primary" @click="executeExport" :loading="exporting">
          <el-icon><Download /></el-icon> 导出
        </el-button>
      </template>
    </el-dialog>

    <!-- AI审稿对话框 -->
    <el-dialog v-model="showReviewDialog" title="AI学术审稿" width="800px" :close-on-click-modal="false">
      <div class="review-dialog">
        <!-- 期刊选择 -->
        <div class="journal-selection">
          <h4><el-icon><Reading /></el-icon> 选择目标期刊/会议</h4>
          <el-select v-model="selectedJournal" placeholder="选择期刊或会议" style="width: 100%" filterable>
            <el-option-group v-for="category in journalCategories" :key="category.name" :label="category.name">
              <el-option
                v-for="journal in category.journals"
                :key="journal.value"
                :label="journal.label"
                :value="journal.value"
              >
                <div class="journal-option">
                  <span class="journal-name">{{ journal.label }}</span>
                  <el-tag size="small" :type="journal.impact === '会议' ? 'warning' : 'success'">
                    {{ journal.impact === '会议' ? '会议' : `IF: ${journal.impact}` }}
                  </el-tag>
                </div>
              </el-option>
            </el-option-group>
          </el-select>

          <!-- 自定义审稿标准 -->
          <div v-if="selectedJournal === 'custom'" class="custom-criteria">
            <el-input
              v-model="customReviewCriteria"
              type="textarea"
              :rows="3"
              placeholder="请输入自定义审稿标准，如：重点关注方法创新性、实验设计合理性..."
            />
          </div>
        </div>

        <!-- 审稿结果展示 -->
        <div v-if="reviewResult" class="review-result">
          <!-- 总体评价 -->
          <div class="overall-assessment">
            <div class="assessment-header">
              <h4><el-icon><TrendCharts /></el-icon> 总体评价</h4>
              <el-tag :type="getDecisionType(reviewResult.decision)" size="large">
                {{ reviewResult.decision }}
              </el-tag>
            </div>
            <div class="overall-score">
              <el-progress
                type="dashboard"
                :percentage="reviewResult.overallScore"
                :color="getScoreColor"
                :width="120"
              >
                <template #default="{ percentage }">
                  <span class="score-value">{{ percentage }}</span>
                  <span class="score-label">总分</span>
                </template>
              </el-progress>
            </div>
            <div class="confidence-level">
              <span>审稿置信度:</span>
              <el-rate v-model="reviewResult.confidence" disabled :max="5" />
            </div>
          </div>

          <!-- 分项评分 -->
          <div class="dimension-scores">
            <h4><el-icon><DataLine /></el-icon> 分项评分</h4>
            <div class="score-grid">
              <div v-for="(score, dimension) in reviewResult.dimensions" :key="dimension" class="score-item">
                <div class="dimension-header">
                  <span class="dimension-name">{{ getDimensionLabel(dimension) }}</span>
                  <span class="dimension-score">{{ score.score }}/10</span>
                </div>
                <el-progress :percentage="score.score * 10" :color="getProgressColor(score.score * 10)" :stroke-width="8" />
                <div class="dimension-comment">{{ score.comment }}</div>
              </div>
            </div>
          </div>

          <!-- 详细意见 -->
          <div class="detailed-comments">
            <el-collapse v-model="activeReviewSections">
              <!-- 主要优点 -->
              <el-collapse-item title="主要优点 (Strengths)" name="strengths">
                <template #title>
                  <div class="collapse-title">
                    <el-icon class="strength-icon"><CircleCheck /></el-icon>
                    <span>主要优点 (Strengths)</span>
                    <el-tag size="small" type="success">{{ reviewResult.strengths?.length || 0 }}</el-tag>
                  </div>
                </template>
                <ul class="comment-list strengths">
                  <li v-for="(item, idx) in reviewResult.strengths" :key="idx">
                    <el-icon><Check /></el-icon>
                    <span>{{ item }}</span>
                  </li>
                </ul>
              </el-collapse-item>

              <!-- 主要问题 -->
              <el-collapse-item title="主要问题 (Weaknesses)" name="weaknesses">
                <template #title>
                  <div class="collapse-title">
                    <el-icon class="weakness-icon"><Warning /></el-icon>
                    <span>主要问题 (Weaknesses)</span>
                    <el-tag size="small" type="danger">{{ reviewResult.weaknesses?.length || 0 }}</el-tag>
                  </div>
                </template>
                <ul class="comment-list weaknesses">
                  <li v-for="(item, idx) in reviewResult.weaknesses" :key="idx">
                    <el-icon><Close /></el-icon>
                    <span>{{ item.issue }}</span>
                    <div v-if="item.suggestion" class="suggestion">
                      <el-icon><Sunny /></el-icon>
                      建议: {{ item.suggestion }}
                    </div>
                    <div v-if="item.blockIndex >= 0" class="location">
                      <el-button size="small" text type="primary" @click="navigateToBlock(item.blockIndex)">
                        <el-icon><Location /></el-icon> 定位到第 {{ item.blockIndex + 1 }} 段
                      </el-button>
                    </div>
                  </li>
                </ul>
              </el-collapse-item>

              <!-- 具体修改建议 -->
              <el-collapse-item title="修改建议 (Suggestions)" name="suggestions">
                <template #title>
                  <div class="collapse-title">
                    <el-icon class="suggestion-icon"><MagicStick /></el-icon>
                    <span>修改建议 (Suggestions)</span>
                    <el-tag size="small" type="warning">{{ reviewResult.suggestions?.length || 0 }}</el-tag>
                  </div>
                </template>
                <div class="suggestions-list">
                  <div v-for="(sug, idx) in reviewResult.suggestions" :key="idx" class="suggestion-card">
                    <div class="suggestion-header">
                      <el-tag size="small" :type="getSuggestionPriority(sug.priority)">
                        {{ sug.priority === 'high' ? '必须修改' : sug.priority === 'medium' ? '建议修改' : '可选修改' }}
                      </el-tag>
                      <span class="suggestion-category">{{ sug.category }}</span>
                    </div>
                    <div class="suggestion-content">{{ sug.content }}</div>
                    <div v-if="sug.example" class="suggestion-example">
                      <strong>示例:</strong> {{ sug.example }}
                    </div>
                  </div>
                </div>
              </el-collapse-item>

              <!-- 与期刊匹配度 -->
              <el-collapse-item title="期刊匹配度分析" name="fit">
                <template #title>
                  <div class="collapse-title">
                    <el-icon class="fit-icon"><Connection /></el-icon>
                    <span>期刊匹配度分析</span>
                  </div>
                </template>
                <div class="journal-fit">
                  <div class="fit-score">
                    <span>匹配度:</span>
                    <el-progress :percentage="reviewResult.journalFit?.score || 0" :stroke-width="12" />
                  </div>
                  <div class="fit-analysis">{{ reviewResult.journalFit?.analysis }}</div>
                  <div v-if="reviewResult.journalFit?.alternativeJournals?.length" class="alternative-journals">
                    <strong>推荐替代期刊:</strong>
                    <el-tag v-for="j in reviewResult.journalFit.alternativeJournals" :key="j" size="small" style="margin: 4px">
                      {{ j }}
                    </el-tag>
                  </div>
                </div>
              </el-collapse-item>
            </el-collapse>
          </div>

          <!-- 操作按钮 -->
          <div class="review-actions">
            <el-button @click="exportReviewReport">
              <el-icon><Download /></el-icon> 导出审稿报告
            </el-button>
            <el-button type="primary" @click="applyReviewSuggestions">
              <el-icon><MagicStick /></el-icon> 一键应用建议
            </el-button>
          </div>
        </div>

        <!-- 未审稿时的提示 -->
        <div v-else class="review-placeholder">
          <el-empty description="选择目标期刊后开始AI审稿" :image-size="100">
            <template #image>
              <el-icon style="font-size: 80px; color: #c0c4cc"><Reading /></el-icon>
            </template>
          </el-empty>
          <div class="review-tips">
            <h5>AI审稿将评估以下维度:</h5>
            <div class="tips-grid">
              <div class="tip-item"><el-icon><Star /></el-icon> 创新性 (Novelty)</div>
              <div class="tip-item"><el-icon><Setting /></el-icon> 方法论 (Methodology)</div>
              <div class="tip-item"><el-icon><TrendCharts /></el-icon> 实验设计 (Experiments)</div>
              <div class="tip-item"><el-icon><Document /></el-icon> 写作质量 (Presentation)</div>
              <div class="tip-item"><el-icon><Connection /></el-icon> 相关工作 (Related Work)</div>
              <div class="tip-item"><el-icon><Promotion /></el-icon> 影响力 (Impact)</div>
            </div>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="showReviewDialog = false">关闭</el-button>
        <el-button type="primary" @click="runAIReview" :loading="reviewingPaper" :disabled="!selectedJournal">
          <el-icon><MagicStick /></el-icon> {{ reviewResult ? '重新审稿' : '开始审稿' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Edit, Plus, Search, Loading, Document, Clock, Calendar, Share,
  Promotion, CircleCheck, CircleClose, Warning, Download, CopyDocument,
  Setting, Delete, ChatDotRound, MagicStick, Check, Connection,
  DArrowLeft, DArrowRight, List, View, Lock, FullScreen, Minus,
  RefreshRight, Postcard, Tickets, Monitor, ChatLineSquare, Collection,
  TrendCharts, InfoFilled, RefreshLeft, Lightning, Reading, DataLine, FolderAdd,
  FolderChecked, ArrowDown, DocumentCopy, Camera, Close, Upload,
  Menu, ArrowUp, Location, Checked, Star, Sunny, DocumentAdd, QuestionFilled, Bottom
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import DOMPurify from 'dompurify'
import axios from 'axios'

const md = new MarkdownIt({ html: true, linkify: true })
const API_BASE = 'http://localhost:8000/api/v1'
const getToken = () => localStorage.getItem('token')

// ==================== 状态定义 ====================
// 面板折叠状态
const sourcesPanelCollapsed = ref(false)
const agentPanelCollapsed = ref(false)

// 写作策略
const writeStrategy = ref('rigorous')

// 保存状态
const saving = ref(false)
const saveStatus = ref('draft')  // draft | unsaved | saving | saved
const lastSavedAt = ref(null)
const autoSaveTimer = ref(null)
const contentHash = ref('')  // 用于检测内容变化

// 当前博客
const currentBlog = ref(null)

// Brief 配置
const showBriefDialog = ref(false)
const creatingBlog = ref(false)
const briefForm = ref({
  sourceType: 'custom',
  sourceId: '',
  topic: '',
  audience: 'intermediate',
  tone: 'tutorial',
  wordCount: 2000,
  channel: 'general',
  mustInclude: '',
  mustExclude: '',
  citationRequired: true
})

const wordCountMarks = {
  500: '500',
  1500: '1500',
  2500: '2500',
  3500: '3500',
  5000: '5000'
}

// 来源面板
const sourceQuery = ref('')
const sourceTab = ref('semantic')
const searchingSource = ref(false)
const semanticSources = ref([])
const keywordSources = ref([])
const citedSources = ref([])

// 外部论文搜索
const paperSearchQuery = ref('')
const searchingPapers = ref(false)
const externalPapers = ref([])
const paperSources = ref(['semantic_scholar', 'openalex', 'arxiv'])
const paperLibrary = ref([])  // 收藏的论文库
const citationStyle = ref('gbt7714')  // 引用格式
const findingCitations = ref(-1)  // 正在为哪个块查找引用
const blockCitationCandidates = ref([])  // 块的引用候选

// Evidence Rail - 段落级证据条
const blockAnalyses = ref([])  // 每个块的引用分析结果
const analyzingBlocks = ref(false)  // 是否正在分析块

// 大纲
const showOutlinePanel = ref(false)  // 浮动大纲面板显示状态
const outlinePanelPos = ref({ x: 20, y: 60 })  // 大纲面板位置
const generatingOutline = ref(false)
const outlineData = ref([])
const outlineTreeRef = ref(null)
const outlineEditMode = ref(false)  // 大纲编辑模式
const showApplyOutlineDialog = ref(false)  // 显示应用大纲对话框
const applyingOutline = ref(false)  // 正在应用大纲
const applyOutlineOptions = ref({
  generateDraft: false,  // 是否生成草稿内容
  clearExisting: true    // 是否清空现有内容
})

// 编辑器
const previewMode = ref(false)
const contentBlocks = ref([])
const activeBlockIndex = ref(-1)
const blockLoading = ref(-1)
const aiCommand = ref('')

// 标题生成
const generatingTitle = ref(false)

// 语气选择器
const showTonePopover = ref(false)
const toneBlockIndex = ref(-1)

// AI 助手
const agentTab = ref('assistant')
const aiLoading = ref('')
const aiMessages = ref([])
const generateBlocksMode = ref(true)  // 生成内容块模式（默认开启）
const aiChatInput = ref('')
const aiChatLoading = ref(false)

// 块级 AI 操作
const showBlockAIPopover = ref(-1)  // 显示哪个块的 AI 弹窗
const blockAIPrompt = ref('')       // 块级 AI 提问内容
const blockAILoading = ref(false)   // 块级 AI 加载状态
const pendingAction = ref(null)     // 待应用的 AI 动作
const pendingActions = ref([])      // 待应用的动作列表

// 图表相关
const chartLoading = ref(-1)        // 正在加载的图表块索引
const chartRefs = ref({})           // 图表DOM引用

// 导出相关
const showExportDialog = ref(false)
const exporting = ref(false)
const exportForm = ref({
  format: 'markdown',
  author: '',
  latexTemplate: 'article',
  citationStyle: 'gbt7714'
})

// 论文模式导航
const paperMode = ref(false)           // 是否开启论文模式
const showTocPanel = ref(false)        // 显示目录面板
const documentSearch = ref('')         // 文档内搜索
const searchResults = ref([])          // 搜索结果
const searchHighlightIndex = ref(-1)   // 当前高亮的搜索结果索引
const documentIssues = ref([])         // 文档问题列表
const showIssuesPanel = ref(false)     // 显示问题面板
const reviewingDocument = ref(false)   // 正在审阅文档

// AI审稿功能
const showReviewDialog = ref(false)    // 显示审稿对话框
const reviewingPaper = ref(false)      // 正在审稿
const selectedJournal = ref('')        // 选择的期刊
const reviewResult = ref(null)         // 审稿结果
const journalList = ref([
  { value: 'nature', label: 'Nature', category: '综合', impact: '69.5' },
  { value: 'science', label: 'Science', category: '综合', impact: '63.7' },
  { value: 'cell', label: 'Cell', category: '生物', impact: '66.8' },
  { value: 'ieee_tpami', label: 'IEEE TPAMI', category: '计算机', impact: '24.3' },
  { value: 'acm_computing', label: 'ACM Computing Surveys', category: '计算机', impact: '16.6' },
  { value: 'neurips', label: 'NeurIPS', category: 'AI/ML', impact: '会议' },
  { value: 'icml', label: 'ICML', category: 'AI/ML', impact: '会议' },
  { value: 'cvpr', label: 'CVPR', category: '计算机视觉', impact: '会议' },
  { value: 'acl', label: 'ACL', category: 'NLP', impact: '会议' },
  { value: 'emnlp', label: 'EMNLP', category: 'NLP', impact: '会议' },
  { value: 'chinese_core', label: '中文核心期刊', category: '中文', impact: '核心' },
  { value: 'cssci', label: 'CSSCI', category: '社科', impact: '核心' },
  { value: 'custom', label: '自定义标准', category: '通用', impact: '-' }
])
const customReviewCriteria = ref('')   // 自定义审稿标准
const activeReviewSections = ref(['strengths', 'weaknesses'])  // 展开的审稿意见区域

// 期刊分类（计算属性）
const journalCategories = computed(() => {
  const categories = {}
  journalList.value.forEach(j => {
    if (!categories[j.category]) {
      categories[j.category] = { name: j.category, journals: [] }
    }
    categories[j.category].journals.push(j)
  })
  return Object.values(categories)
})

// 质量面板
const qualityChartRef = ref(null)
const qualityMetrics = ref({
  structure: 75,
  readability: 80,
  citations: 60,
  terminology: 70
})
const qualitySuggestions = ref([
  { type: 'warning', text: '第3段缺少引用来源' },
  { type: 'info', text: '建议添加更多代码示例' }
])

// Agent 时间线
const agentTimeline = ref([])

// 版本历史
const versionHistory = ref([])
const showDiffDialog = ref(false)
const diffOldContent = ref('')
const diffNewContent = ref('')

// 引用详情
const showCitationDialog = ref(false)
const currentCitation = ref(null)

// ==================== 生命周期 ====================
onMounted(() => {
  // 设置自动保存
  setupAutoSave()

  // 尝试恢复上次编辑的状态
  restoreEditorState()

  // 加载已保存的博客列表（如果有）
  loadSavedBlogs()

  // 监听页面关闭事件，提示保存
  window.addEventListener('beforeunload', handleBeforeUnload)

  // 监听页面可见性变化，切换标签页时自动保存
  document.addEventListener('visibilitychange', handleVisibilityChange)
})

// 组件卸载前保存状态
onBeforeUnmount(() => {
  // 保存当前编辑状态
  saveEditorState()

  // 清理事件监听
  window.removeEventListener('beforeunload', handleBeforeUnload)
  document.removeEventListener('visibilitychange', handleVisibilityChange)

  // 清理自动保存定时器
  if (autoSaveTimer.value) {
    clearInterval(autoSaveTimer.value)
  }
})

// 页面可见性变化处理（切换标签页时）
const handleVisibilityChange = () => {
  if (document.hidden) {
    // 页面隐藏时保存状态
    saveEditorState()
  }
}

// 保存编辑器状态到localStorage
const saveEditorState = () => {
  if (!currentBlog.value) return

  try {
    const editorState = {
      currentBlog: currentBlog.value,
      contentBlocks: contentBlocks.value,
      citedSources: citedSources.value,
      outline: outlineData.value,
      aiMessages: aiMessages.value.slice(-20), // 只保存最近20条AI消息
      timestamp: Date.now()
    }
    localStorage.setItem('blogStudio_editorState', JSON.stringify(editorState))
    console.log('[BlogStudio] 编辑状态已保存')
  } catch (e) {
    console.error('[BlogStudio] 保存编辑状态失败:', e)
  }
}

// 恢复编辑器状态
const restoreEditorState = () => {
  try {
    const savedState = localStorage.getItem('blogStudio_editorState')
    if (!savedState) return

    const editorState = JSON.parse(savedState)

    // 检查保存时间，超过24小时不恢复
    const maxAge = 24 * 60 * 60 * 1000 // 24小时
    if (Date.now() - editorState.timestamp > maxAge) {
      localStorage.removeItem('blogStudio_editorState')
      return
    }

    // 恢复状态
    if (editorState.currentBlog) {
      currentBlog.value = editorState.currentBlog
    }
    if (editorState.contentBlocks && editorState.contentBlocks.length > 0) {
      contentBlocks.value = editorState.contentBlocks
    }
    if (editorState.citedSources) {
      citedSources.value = editorState.citedSources
    }
    if (editorState.outline) {
      outlineData.value = editorState.outline
    }
    if (editorState.aiMessages) {
      aiMessages.value = editorState.aiMessages
    }

    ElMessage.success('已恢复上次编辑的内容')
    console.log('[BlogStudio] 编辑状态已恢复')
  } catch (e) {
    console.error('[BlogStudio] 恢复编辑状态失败:', e)
    localStorage.removeItem('blogStudio_editorState')
  }
}

// 加载已保存的博客
const loadSavedBlogs = () => {
  try {
    const savedBlogs = JSON.parse(localStorage.getItem('savedBlogs') || '{}')
    // 可以在这里实现博客列表加载
    console.log('已保存的博客数量:', Object.keys(savedBlogs).length)
  } catch (e) {
    console.error('加载已保存博客失败:', e)
  }
}

// 页面关闭前提示
const handleBeforeUnload = (e) => {
  if (currentBlog.value && saveStatus.value === 'unsaved') {
    e.preventDefault()
    e.returnValue = '您有未保存的更改，确定要离开吗？'
    return e.returnValue
  }
}

// ==================== 计算属性 ====================
const getAudienceLabel = (audience) => {
  const labels = { beginner: '小白', intermediate: '进阶', expert: '专家' }
  return labels[audience] || '进阶'
}

const getToneLabel = (tone) => {
  const labels = { formal: '正式', casual: '轻松', tutorial: '教程' }
  return labels[tone] || '教程'
}

// ==================== 来源搜索 ====================
const searchSources = async () => {
  if (!sourceQuery.value.trim()) {
    ElMessage.warning('请输入搜索关键词')
    return
  }

  searchingSource.value = true
  try {
    const response = await axios.get(`${API_BASE}/discover`, {
      params: { query: sourceQuery.value, top_k: 10 },
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    // 分离语义匹配和关键词匹配
    const results = response.data.results || []
    semanticSources.value = results.filter(r => r.match_type === 'semantic' || !r.match_type)
    keywordSources.value = results.filter(r => r.match_type === 'keyword')

    // 标记已引用的来源
    semanticSources.value.forEach(s => {
      s.cited = citedSources.value.some(c => c.source === s.source)
    })

    addTimelineStep('KnowledgeAgent', '知识检索', `搜索: ${sourceQuery.value}`, 'completed', `找到 ${results.length} 条结果`)
  } catch (error) {
    ElMessage.error('搜索失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    searchingSource.value = false
  }
}

const insertCitation = (source) => {
  if (activeBlockIndex.value >= 0 && activeBlockIndex.value < contentBlocks.value.length) {
    const block = contentBlocks.value[activeBlockIndex.value]
    if (!block.citations) block.citations = []
    block.citations.push(source)

    // 添加到已引用列表
    if (!citedSources.value.some(c => c.source === source.source)) {
      citedSources.value.push(source)
    }

    // 标记来源为已引用
    source.cited = true

    ElMessage.success('引用已插入')
    saveVersion('添加引用')
  } else {
    ElMessage.warning('请先选择一个段落')
  }
}

const removeCitation = (idx) => {
  citedSources.value.splice(idx, 1)
}

const getCitationIndex = (cite) => {
  return citedSources.value.findIndex(c => c.source === cite.source) + 1
}

const showCitationDetail = (cite) => {
  currentCitation.value = cite
  showCitationDialog.value = true
}

// Citation Card 辅助方法
const formatCiteAuthors = (authors) => {
  if (!authors || authors.length === 0) return ''
  const names = authors.slice(0, 2).map(a => {
    if (typeof a === 'string') return a
    return a.family ? `${a.given || ''} ${a.family}`.trim() : a.name || ''
  })
  return names.join(', ') + (authors.length > 2 ? ' 等' : '')
}

const getCiteYear = (issued) => {
  if (!issued) return ''
  if (issued['date-parts'] && issued['date-parts'][0]) {
    return issued['date-parts'][0][0]
  }
  return issued.year || ''
}

const removeCitationFromBlock = (block, citeIdx) => {
  if (block.citations && block.citations[citeIdx]) {
    const cite = block.citations[citeIdx]
    block.citations.splice(citeIdx, 1)

    // 检查是否还有其他块引用了这个来源
    const stillUsed = contentBlocks.value.some(b =>
      b.citations?.some(c => c.source === cite.source)
    )

    // 如果没有其他块引用，从已引用列表中移除
    if (!stillUsed) {
      const idx = citedSources.value.findIndex(c => c.source === cite.source)
      if (idx !== -1) {
        citedSources.value.splice(idx, 1)
      }
    }

    ElMessage.success('引用已移除')
    saveVersion('移除引用')
  }
}

const getScoreType = (score) => {
  if (score >= 0.8) return 'success'
  if (score >= 0.6) return 'warning'
  return 'info'
}

// ==================== 外部论文搜索 ====================
const searchExternalPapers = async () => {
  if (!paperSearchQuery.value.trim()) {
    ElMessage.warning('请输入搜索关键词')
    return
  }

  searchingPapers.value = true
  addTimelineStep('ScholarSearchAgent', '学术搜索', `搜索: ${paperSearchQuery.value}`, 'running')

  try {
    const response = await axios.post(`${API_BASE}/papers/search`, {
      query: paperSearchQuery.value,
      limit: 10,
      sources: paperSources.value
    }, {
      headers: { Authorization: `Bearer ${getToken()}` },
      timeout: 60000
    })

    externalPapers.value = response.data.papers || []
    addTimelineStep('ScholarSearchAgent', '学术搜索', '搜索完成', 'completed', `找到 ${externalPapers.value.length} 篇论文`)
  } catch (error) {
    ElMessage.error('搜索失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('ScholarSearchAgent', '学术搜索', '搜索失败', 'error')
  } finally {
    searchingPapers.value = false
  }
}

const formatPaperAuthors = (authors) => {
  if (!authors || authors.length === 0) return '未知作者'
  const names = authors.slice(0, 3).map(a => {
    if (typeof a === 'string') return a
    return a.family ? `${a.given || ''} ${a.family}`.trim() : a.name || '未知'
  })
  return names.join(', ') + (authors.length > 3 ? ' 等' : '')
}

const getPaperYear = (issued) => {
  if (!issued) return ''
  if (issued['date-parts'] && issued['date-parts'][0]) {
    return issued['date-parts'][0][0]
  }
  return issued.year || ''
}

const showPaperDetail = (paper) => {
  // 显示论文详情弹窗
  currentCitation.value = {
    source: paper.title,
    page: paper.DOI || paper.arxiv_id || '',
    score: paper.relevance_score || 0,
    snippet: paper.abstract || paper.matched_snippet || '无摘要',
    paper: paper
  }
  showCitationDialog.value = true
}

const insertPaperCitation = (paper) => {
  const citation = {
    source: paper.title,
    snippet: paper.abstract?.substring(0, 200) || '',
    score: paper.relevance_score || 0.8,
    page: paper.DOI || '',
    paper: paper,
    type: 'external'
  }

  if (activeBlockIndex.value >= 0 && activeBlockIndex.value < contentBlocks.value.length) {
    const block = contentBlocks.value[activeBlockIndex.value]
    if (!block.citations) block.citations = []
    block.citations.push(citation)

    if (!citedSources.value.some(c => c.source === citation.source)) {
      citedSources.value.push(citation)
    }

    ElMessage.success('论文引用已插入')
    saveVersion('添加外部论文引用')
  } else {
    // 如果没有选中段落，直接添加到引用库
    if (!citedSources.value.some(c => c.source === citation.source)) {
      citedSources.value.push(citation)
      ElMessage.success('论文已添加到引用库')
    } else {
      ElMessage.info('该论文已在引用库中')
    }
  }
}

const addToLibrary = (paper) => {
  if (!paperLibrary.value.some(p => p.id === paper.id)) {
    paperLibrary.value.push(paper)
    ElMessage.success('已收藏到文献库')
  } else {
    ElMessage.info('该论文已在文献库中')
  }
}

// 一键找引用功能
const findCitationsForBlock = async (blockIdx) => {
  const block = contentBlocks.value[blockIdx]
  if (!block || !block.content.trim()) {
    ElMessage.warning('段落内容为空')
    return
  }

  findingCitations.value = blockIdx
  addTimelineStep('CitationAgent', '一键找引用', `为段落 ${blockIdx + 1} 搜索学术论文`, 'running')

  try {
    const response = await axios.post(`${API_BASE}/papers/workflow/find-for-paragraph`, {
      paragraph: block.content,
      paragraph_index: blockIdx,
      limit: 3
    }, {
      headers: { Authorization: `Bearer ${getToken()}` },
      timeout: 120000
    })

    const candidates = response.data.candidates || []

    if (candidates.length === 0) {
      ElMessage.info('未找到相关论文，请尝试修改段落内容或手动搜索')
      addTimelineStep('CitationAgent', '一键找引用', '未找到相关论文', 'completed')
      return
    }

    // 显示找到的论文候选
    blockCitationCandidates.value = candidates

    // 切换到外部文献Tab并显示结果
    sourceTab.value = 'external'
    externalPapers.value = candidates.map(c => c.paper)

    addTimelineStep('CitationAgent', '一键找引用', '搜索完成', 'completed', `找到 ${candidates.length} 篇相关论文`)
    ElMessage.success(`找到 ${candidates.length} 篇相关论文，请在左侧面板查看`)
  } catch (error) {
    ElMessage.error('查找引用失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('CitationAgent', '一键找引用', '搜索失败', 'error')
  } finally {
    findingCitations.value = -1
  }
}

// 为块搜索来源（原有方法，用于无引用警告）
const searchForBlock = (blockIdx) => {
  const block = contentBlocks.value[blockIdx]
  if (block && block.content) {
    // 提取关键词作为搜索词
    const keywords = block.content.slice(0, 100).replace(/[^\u4e00-\u9fa5a-zA-Z0-9\s]/g, ' ').trim()
    sourceQuery.value = keywords
    searchSources()
  }
}

// ==================== Evidence Rail 段落级证据条 ====================
// 获取块的引用状态
const getBlockCitationStatus = (block, idx) => {
  // 如果有分析结果，使用分析结果
  if (blockAnalyses.value[idx]) {
    return blockAnalyses.value[idx].citation_status
  }

  // 否则根据本地状态判断
  if (block.citations && block.citations.length > 0) {
    return 'sufficient'
  }

  // 检查是否是观点类型（标题、引用块通常不需要引用）
  if (block.type === 'heading' || block.type === 'quote') {
    return 'opinion'
  }

  // 检查是否包含需要引用的内容
  if (block.needsCitation) {
    return 'needs_citation'
  }

  // 检测内容中是否有需要引用的模式
  const content = block.content || ''
  const citationPatterns = [/\d+%/, /研究表明/, /据统计/, /数据显示/, /实验证明/, /结果表明/]
  if (citationPatterns.some(p => p.test(content))) {
    return 'needs_citation'
  }

  return 'opinion'
}

// 获取 Evidence Rail 的 CSS 类
const getEvidenceRailClass = (block, idx) => {
  const status = getBlockCitationStatus(block, idx)
  return {
    'sufficient': status === 'sufficient',
    'needs-citation': status === 'needs_citation',
    'opinion': status === 'opinion'
  }
}

// 获取 Evidence Rail 的提示文本
const getEvidenceTooltip = (block, idx) => {
  const status = getBlockCitationStatus(block, idx)
  const citationCount = block.citations?.length || 0

  switch (status) {
    case 'sufficient':
      return `引用充足 (${citationCount} 个引用)`
    case 'needs_citation':
      return '此段落包含事实陈述，建议添加引用'
    case 'opinion':
      return '观点/标题段落，无需引用'
    default:
      return '点击分析引用状态'
  }
}

// 点击 Evidence Rail 的处理
const handleEvidenceClick = (block, idx) => {
  const status = getBlockCitationStatus(block, idx)

  if (status === 'needs_citation') {
    // 如果需要引用，触发一键找引用
    findCitationsForBlock(idx)
  } else if (status === 'sufficient') {
    // 如果已有引用，显示引用详情
    setActiveBlock(idx)
  }
}

// 分析所有段落的引用状态
const analyzeAllBlocksCitation = async () => {
  if (!currentBlog.value || contentBlocks.value.length === 0) return

  analyzingBlocks.value = true
  addTimelineStep('ReviewerAgent', '分析引用状态', '扫描全文段落', 'running')

  try {
    // 提取所有段落内容
    const paragraphs = contentBlocks.value
      .filter(b => b.type === 'paragraph' && b.content.trim())
      .map(b => b.content)

    if (paragraphs.length === 0) {
      analyzingBlocks.value = false
      return
    }

    const response = await axios.post(`${API_BASE}/papers/workflow/analyze-paragraphs`, {
      paragraphs
    }, {
      headers: { Authorization: `Bearer ${getToken()}` },
      timeout: 60000
    })

    // 更新分析结果
    const analyses = response.data.analyses || []
    let analysisIdx = 0

    contentBlocks.value.forEach((block, idx) => {
      if (block.type === 'paragraph' && block.content.trim()) {
        if (analyses[analysisIdx]) {
          blockAnalyses.value[idx] = analyses[analysisIdx]
          // 更新 needsCitation 标记
          block.needsCitation = analyses[analysisIdx].citation_status === 'needs_citation'
        }
        analysisIdx++
      }
    })

    // 更新质量指标
    const summary = response.data.summary || {}
    qualityMetrics.value.citations = Math.round(
      (summary.sufficient || 0) / (summary.total_paragraphs || 1) * 100
    )

    // 更新建议
    if (summary.needs_citation > 0) {
      qualitySuggestions.value = qualitySuggestions.value.filter(s => !s.text.includes('缺少引用'))
      qualitySuggestions.value.unshift({
        type: 'warning',
        text: `${summary.needs_citation} 个段落缺少引用来源`
      })
    }

    addTimelineStep('ReviewerAgent', '分析引用状态', '分析完成', 'completed',
      `${summary.sufficient || 0}/${summary.total_paragraphs || 0} 段落引用充足`)
  } catch (error) {
    console.error('分析引用状态失败:', error)
    addTimelineStep('ReviewerAgent', '分析引用状态', '分析失败', 'error')
  } finally {
    analyzingBlocks.value = false
  }
}

// ==================== References 参考文献区 ====================
// 获取格式化的引用文本
const getFormattedCitation = (cite) => {
  const paper = cite.paper || cite
  const style = citationStyle.value

  // 获取作者
  const authors = paper.author || []
  let authorStr = ''
  if (authors.length > 0) {
    const names = authors.slice(0, 3).map(a => {
      if (typeof a === 'string') return a
      return a.family ? `${a.family}${a.given ? ' ' + a.given.charAt(0) + '.' : ''}` : a.name || ''
    })
    authorStr = names.join(', ')
    if (authors.length > 3) authorStr += ' et al.'
  }

  // 获取年份
  let year = ''
  if (paper.issued) {
    if (paper.issued['date-parts'] && paper.issued['date-parts'][0]) {
      year = paper.issued['date-parts'][0][0]
    } else if (paper.issued.year) {
      year = paper.issued.year
    }
  }

  // 获取标题
  const title = paper.title || cite.source || '未知标题'

  // 获取期刊/来源
  const journal = paper['container-title'] || paper.container_title || paper.source || ''

  // 获取DOI
  const doi = paper.DOI || ''

  // 根据格式生成引用
  switch (style) {
    case 'apa':
      // APA 7th: Author, A. A. (Year). Title. Journal. DOI
      return `${authorStr}${year ? ` (${year})` : ''}. ${title}${journal ? `. ${journal}` : ''}${doi ? `. https://doi.org/${doi}` : ''}`

    case 'ieee':
      // IEEE: [n] A. Author, "Title," Journal, year.
      return `${authorStr}, "${title},"${journal ? ` ${journal},` : ''}${year ? ` ${year}` : ''}${doi ? `. DOI: ${doi}` : ''}.`

    case 'gbt7714':
      // GB/T 7714: 作者. 标题[J]. 期刊, 年份.
      return `${authorStr}. ${title}[J]${journal ? `. ${journal}` : ''}${year ? `, ${year}` : ''}${doi ? `. DOI: ${doi}` : ''}.`

    case 'bibtex':
      // BibTeX格式
      const key = (authorStr.split(',')[0] || 'unknown').toLowerCase().replace(/\s/g, '') + (year || '')
      return `@article{${key},\n  author = {${authorStr}},\n  title = {${title}},\n  journal = {${journal}},\n  year = {${year}},\n  doi = {${doi}}\n}`

    default:
      return `${authorStr}${year ? ` (${year})` : ''}. ${title}${journal ? `. ${journal}` : ''}`
  }
}

// 格式切换时重新格式化所有引用
const formatAllCitations = () => {
  // 触发视图更新
  ElMessage.success(`已切换为 ${getCitationStyleLabel(citationStyle.value)} 格式`)
}

// 获取引用格式标签
const getCitationStyleLabel = (style) => {
  const labels = {
    'gbt7714': 'GB/T 7714',
    'apa': 'APA 7th',
    'ieee': 'IEEE',
    'bibtex': 'BibTeX'
  }
  return labels[style] || style
}

// 复制参考文献到剪贴板
const copyReferences = async () => {
  if (citedSources.value.length === 0) {
    ElMessage.warning('暂无参考文献')
    return
  }

  const refs = citedSources.value.map((cite, idx) => {
    return `[${idx + 1}] ${getFormattedCitation(cite)}`
  }).join('\n\n')

  try {
    await navigator.clipboard.writeText(refs)
    ElMessage.success('参考文献已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败，请手动复制')
  }
}

// 导出BibTeX文件
const exportBibtex = async () => {
  if (citedSources.value.length === 0) {
    ElMessage.warning('暂无参考文献')
    return
  }

  try {
    // 调用后端API格式化为BibTeX
    const papers = citedSources.value.map(cite => {
      const paper = cite.paper || cite
      return {
        id: paper.id || cite.source,
        title: paper.title || cite.source,
        author: paper.author || [],
        issued: paper.issued,
        'container-title': paper['container-title'] || paper.container_title || '',
        DOI: paper.DOI || '',
        volume: paper.volume || '',
        issue: paper.issue || '',
        page: paper.page || '',
        arxiv_id: paper.arxiv_id || ''
      }
    })

    const response = await axios.post(`${API_BASE}/papers/export-bibtex`, papers, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    const bibtex = response.data.bibtex || ''

    // 创建下载
    const blob = new Blob([bibtex], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `references_${Date.now()}.bib`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)

    ElMessage.success('BibTeX文件已导出')
  } catch (error) {
    // 降级：本地生成BibTeX
    const bibtexEntries = citedSources.value.map(cite => {
      const oldStyle = citationStyle.value
      citationStyle.value = 'bibtex'
      const entry = getFormattedCitation(cite)
      citationStyle.value = oldStyle
      return entry
    }).join('\n\n')

    const blob = new Blob([bibtexEntries], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `references_${Date.now()}.bib`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)

    ElMessage.success('BibTeX文件已导出（本地生成）')
  }
}

// 从全局引用列表中移除引用
const removeGlobalCitation = (idx) => {
  const cite = citedSources.value[idx]
  if (!cite) return

  // 从所有块中移除该引用
  contentBlocks.value.forEach(block => {
    if (block.citations) {
      block.citations = block.citations.filter(c => c.source !== cite.source)
    }
  })

  // 从全局列表移除
  citedSources.value.splice(idx, 1)

  ElMessage.success('引用已移除')
  saveVersion('移除全局引用')
}

// ==================== 大纲生成 ====================
const generateOutline = async () => {
  if (!currentBlog.value) return

  generatingOutline.value = true
  addTimelineStep('OutlineAgent', '生成大纲', '分析主题，构建文章结构', 'running')

  try {
    const response = await axios.post(`${API_BASE}/blog/generate-outline`, {
      topic: currentBlog.value.title || briefForm.value.topic,
      audience: currentBlog.value.brief?.audience || 'intermediate',
      style: currentBlog.value.brief?.tone || 'tutorial'
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    outlineData.value = response.data.outline || []
    showOutlinePanel.value = true

    addTimelineStep('OutlineAgent', '生成大纲', '大纲生成完成', 'completed', `${outlineData.value.length} 个章节`)
    saveVersion('生成大纲')
  } catch (error) {
    ElMessage.error('生成大纲失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('OutlineAgent', '生成大纲', '生成失败', 'error')
  } finally {
    generatingOutline.value = false
  }
}

const handleOutlineDrop = () => {
  // 处理大纲拖拽排序
  saveVersion('调整大纲顺序')
}

// ==================== 大纲操作增强 ====================
// 切换大纲编辑模式
const toggleOutlineEditMode = () => {
  outlineEditMode.value = !outlineEditMode.value
}

// 拖动大纲面板
let isDraggingOutline = false
let outlineDragOffset = { x: 0, y: 0 }

const startDragOutlinePanel = (e) => {
  isDraggingOutline = true
  outlineDragOffset = {
    x: e.clientX - outlinePanelPos.value.x,
    y: e.clientY - outlinePanelPos.value.y
  }
  document.addEventListener('mousemove', dragOutlinePanel)
  document.addEventListener('mouseup', stopDragOutlinePanel)
}

const dragOutlinePanel = (e) => {
  if (!isDraggingOutline) return
  outlinePanelPos.value = {
    x: Math.max(0, e.clientX - outlineDragOffset.x),
    y: Math.max(0, e.clientY - outlineDragOffset.y)
  }
}

const stopDragOutlinePanel = () => {
  isDraggingOutline = false
  document.removeEventListener('mousemove', dragOutlinePanel)
  document.removeEventListener('mouseup', stopDragOutlinePanel)
}

// 编辑大纲节点
const editOutlineNode = (data) => {
  data.editing = true
}

// 添加子节点
const addOutlineChild = (data) => {
  if (!data.children) {
    data.children = []
  }
  data.children.push({
    id: Date.now(),
    title: '新章节',
    children: [],
    citationCount: 0,
    editing: true
  })
}

// 删除大纲节点
const deleteOutlineNode = (node, data) => {
  const parent = node.parent
  const children = parent.data.children || parent.data
  const index = children.findIndex(d => d.id === data.id)
  if (index > -1) {
    children.splice(index, 1)
  }
}

// 计算大纲将生成的块数量
const getOutlineBlockCount = () => {
  let count = 0
  const countItems = (items) => {
    for (const item of items) {
      count += 2  // 标题 + 段落
      if (item.children && item.children.length > 0) {
        countItems(item.children)
      }
    }
  }
  countItems(outlineData.value)
  return count
}

// 应用大纲到正文
const applyOutlineToContent = async () => {
  if (outlineData.value.length === 0) {
    ElMessage.warning('大纲为空，请先生成或添加大纲')
    return
  }

  applyingOutline.value = true
  addTimelineStep('OutlineAgent', '应用大纲', '正在生成文章结构', 'running')

  try {
    if (applyOutlineOptions.value.generateDraft) {
      // 调用后端 API 生成带草稿的内容
      const response = await axios.post(`${API_BASE}/editor/action/outline-to-content`, {
        outline: outlineData.value,
        generate_draft: true,
        context: {
          title: currentBlog.value?.title || '',
          audience: currentBlog.value?.brief?.audience || 'intermediate',
          tone: currentBlog.value?.brief?.tone || 'tutorial'
        }
      }, {
        headers: { Authorization: `Bearer ${getToken()}` },
        timeout: 120000
      })

      const actions = response.data.actions || []
      const newBlocks = []

      for (const action of actions) {
        newBlocks.push({
          id: Date.now() + Math.random(),
          type: action.blockType || action.block_type || 'paragraph',
          level: action.headingLevel || action.heading_level || 2,
          content: action.content || '',
          citations: [],
          needsCitation: false
        })
      }

      if (applyOutlineOptions.value.clearExisting) {
        contentBlocks.value = newBlocks
      } else {
        contentBlocks.value.push(...newBlocks)
      }

      addTimelineStep('OutlineAgent', '应用大纲', '草稿生成完成', 'completed', `生成 ${newBlocks.length} 个内容块`)
    } else {
      // 本地生成空结构
      generateOutlineBlocks(false)
    }

    showApplyOutlineDialog.value = false
    saveVersion('应用大纲')
    ElMessage.success('大纲已应用到正文')
  } catch (error) {
    ElMessage.error('应用大纲失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('OutlineAgent', '应用大纲', '应用失败', 'error')
  } finally {
    applyingOutline.value = false
  }
}

// 处理大纲应用下拉菜单
const handleOutlineApply = async (command) => {
  if (outlineData.value.length === 0) {
    ElMessage.warning('大纲为空，请先生成或添加大纲')
    return
  }

  switch (command) {
    case 'toBlocks':
      // 生成正文骨架（只有标题和空段落）
      generateOutlineBlocks(false)
      break
    case 'toBlocksWithDraft':
      // 生成正文并填充内容
      applyOutlineOptions.value.generateDraft = true
      applyOutlineOptions.value.clearExisting = true
      await applyOutlineToContent()
      break
    case 'toAiChat':
      // 发送到AI对话
      sendOutlineToAiChat()
      break
  }
}

// 生成大纲对应的内容块
const generateOutlineBlocks = (withDraft = false) => {
  const newBlocks = []

  const processOutlineItem = (item, level = 2) => {
    // 添加标题块
    newBlocks.push({
      id: Date.now() + Math.random(),
      type: 'heading',
      level: level,
      content: item.title,
      citations: []
    })

    // 添加空段落块
    newBlocks.push({
      id: Date.now() + Math.random(),
      type: 'paragraph',
      content: '',
      citations: [],
      needsCitation: false
    })

    // 处理子项
    if (item.children && item.children.length > 0) {
      for (const child of item.children) {
        processOutlineItem(child, level + 1)
      }
    }
  }

  for (const item of outlineData.value) {
    processOutlineItem(item)
  }

  contentBlocks.value = newBlocks
  addTimelineStep('OutlineAgent', '应用大纲', '结构生成完成', 'completed', `生成 ${newBlocks.length} 个内容块`)
  saveVersion('应用大纲骨架')
  ElMessage.success(`已生成 ${newBlocks.length} 个内容块`)
}

// 将大纲转换为Markdown格式
const outlineToMarkdown = (outlineTree, depth = 0) => {
  const lines = []
  for (const item of outlineTree) {
    lines.push(`${'  '.repeat(depth)}- ${item.title}`)
    if (item.children && item.children.length > 0) {
      lines.push(...outlineToMarkdown(item.children, depth + 1))
    }
  }
  return lines
}

// 发送大纲到AI对话
const sendOutlineToAiChat = () => {
  const outlineMarkdown = outlineToMarkdown(outlineData.value).join('\n')
  const prompt = `请根据以下大纲逐章节生成详细的正文内容。每个章节需要：
1. 详细的解释和说明
2. 适当的代码示例（如适用）
3. 实际应用场景

大纲：
${outlineMarkdown}

请开启"生成内容块"模式，这样我可以直接将生成的内容应用到编辑器中。`

  // 填充到AI对话输入框
  aiChatInput.value = prompt
  // 开启生成内容块模式
  generateBlocksMode.value = true
  // 切换到AI助手面板
  agentTab.value = 'assistant'

  ElMessage.success('大纲已发送到AI对话，请点击发送按钮生成内容')
}

// ==================== 块编辑器 ====================
const setActiveBlock = (idx) => {
  activeBlockIndex.value = idx
}

const addBlock = (type) => {
  const newBlock = {
    id: Date.now(),
    type: type === 'ai' ? 'paragraph' : type,
    content: '',
    level: type === 'heading' ? 2 : undefined,
    citations: [],
    needsCitation: false
  }

  // 数据块和图表块的特殊初始化
  if (type === 'data') {
    newBlock.title = ''
    newBlock.parsedData = []
  } else if (type === 'chart') {
    newBlock.title = ''
    newBlock.chartType = 'bar'
    newBlock.chartSpec = null
    newBlock.description = ''
  }

  contentBlocks.value.push(newBlock)
  activeBlockIndex.value = contentBlocks.value.length - 1

  if (type === 'ai') {
    // 触发 AI 生成
    aiBlockAction('generate', contentBlocks.value.length - 1)
  }

  saveVersion('添加块')
}

// ==================== 图表相关方法 ====================
// 设置图表DOM引用
const setChartRef = (el, idx) => {
  if (el) {
    chartRefs.value[idx] = el
  }
}

// 解析CSV数据
const parseDataFromCSV = (idx) => {
  const block = contentBlocks.value[idx]
  if (!block || !block.content.trim()) {
    ElMessage.warning('请先输入CSV格式数据')
    return
  }

  try {
    const lines = block.content.trim().split('\n')
    if (lines.length < 2) {
      ElMessage.warning('数据至少需要包含表头和一行数据')
      return
    }

    const headers = lines[0].split(',').map(h => h.trim())
    const data = []

    for (let i = 1; i < lines.length; i++) {
      const values = lines[i].split(',').map(v => v.trim())
      const row = {}
      headers.forEach((header, j) => {
        row[header] = values[j] || ''
      })
      data.push(row)
    }

    block.parsedData = data
    ElMessage.success(`成功解析 ${data.length} 行数据`)
  } catch (error) {
    ElMessage.error('解析CSV数据失败: ' + error.message)
  }
}

// 获取数据列
const getDataColumns = (block) => {
  if (!block.parsedData || block.parsedData.length === 0) return []
  return Object.keys(block.parsedData[0])
}

// 从数据生成图表
const generateChartFromData = async (idx) => {
  const block = contentBlocks.value[idx]
  if (!block || !block.content.trim()) {
    ElMessage.warning('请先输入数据')
    return
  }

  chartLoading.value = idx
  addTimelineStep('ChartAgent', '生成图表', '分析数据并生成图表配置', 'running')

  try {
    const response = await axios.post(`${API_BASE}/editor/action/generate-chart`, {
      data: block.content,
      chart_type: null,
      description: block.title || '数据可视化',
      target_block_id: block.id.toString()
    }, {
      headers: { Authorization: `Bearer ${getToken()}` },
      timeout: 60000
    })

    const chartSpec = response.data.chartSpec
    if (chartSpec) {
      // 创建新的图表块
      const chartBlock = {
        id: Date.now(),
        type: 'chart',
        title: chartSpec.title?.text || block.title || '数据图表',
        chartType: chartSpec.series?.[0]?.type || 'bar',
        chartSpec: chartSpec,
        description: '',
        content: '',
        citations: []
      }

      // 在数据块后插入图表块
      contentBlocks.value.splice(idx + 1, 0, chartBlock)

      // 渲染图表
      await nextTick()
      renderChart(idx + 1)

      addTimelineStep('ChartAgent', '生成图表', '图表生成完成', 'completed')
      saveVersion('生成图表')
      ElMessage.success('图表已生成')
    }
  } catch (error) {
    ElMessage.error('生成图表失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('ChartAgent', '生成图表', '生成失败', 'error')
  } finally {
    chartLoading.value = -1
  }
}

// 渲染图表
const renderChart = async (idx) => {
  const block = contentBlocks.value[idx]
  if (!block || block.type !== 'chart' || !block.chartSpec) return

  await nextTick()
  const chartDom = chartRefs.value[idx]
  if (!chartDom) return

  try {
    // 动态导入 ECharts
    const echarts = await import('echarts')

    // 销毁已有实例
    const existingChart = echarts.getInstanceByDom(chartDom)
    if (existingChart) {
      existingChart.dispose()
    }

    // 创建新图表
    const chart = echarts.init(chartDom)
    chart.setOption(block.chartSpec)

    // 响应式调整
    window.addEventListener('resize', () => {
      chart.resize()
    })
  } catch (error) {
    console.error('渲染图表失败:', error)
  }
}

// 更新图表类型
const updateChartType = async (idx) => {
  const block = contentBlocks.value[idx]
  if (!block || !block.chartSpec) return

  // 更新图表类型
  if (block.chartSpec.series && block.chartSpec.series.length > 0) {
    block.chartSpec.series.forEach(s => {
      s.type = block.chartType
    })
  }

  // 重新渲染
  await renderChart(idx)
  saveVersion('更新图表类型')
}

// 编辑图表配置
const editChartConfig = (idx) => {
  const block = contentBlocks.value[idx]
  if (!block || !block.chartSpec) {
    ElMessage.warning('暂无图表配置')
    return
  }

  // 显示配置编辑对话框（简化版：直接在控制台输出）
  console.log('图表配置:', JSON.stringify(block.chartSpec, null, 2))
  ElMessage.info('图表配置已输出到控制台，高级编辑功能开发中')
}

// AI优化图表
const aiOptimizeChart = async (idx) => {
  const block = contentBlocks.value[idx]
  if (!block || !block.chartSpec) {
    ElMessage.warning('请先生成图表')
    return
  }

  chartLoading.value = idx
  addTimelineStep('ChartAgent', 'AI优化图表', '分析图表并优化配置', 'running')

  try {
    const response = await axios.post(`${API_BASE}/blog/ai-generate`, {
      prompt: `请优化以下ECharts图表配置，使其更美观、更专业。保持数据不变，优化颜色、样式、标签等。

当前配置：
${JSON.stringify(block.chartSpec, null, 2)}

请直接返回优化后的JSON配置，不要其他内容。`,
      context: block.title || '数据图表',
      style: 'professional'
    }, {
      headers: { Authorization: `Bearer ${getToken()}` },
      timeout: 60000
    })

    // 尝试解析返回的JSON
    const content = response.data.content || ''
    const jsonMatch = content.match(/\{[\s\S]*\}/)
    if (jsonMatch) {
      const optimizedSpec = JSON.parse(jsonMatch[0])
      block.chartSpec = optimizedSpec
      await renderChart(idx)
      addTimelineStep('ChartAgent', 'AI优化图表', '优化完成', 'completed')
      saveVersion('AI优化图表')
      ElMessage.success('图表已优化')
    } else {
      throw new Error('无法解析优化后的配置')
    }
  } catch (error) {
    ElMessage.error('优化图表失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('ChartAgent', 'AI优化图表', '优化失败', 'error')
  } finally {
    chartLoading.value = -1
  }
}

const deleteBlock = (idx) => {
  contentBlocks.value.splice(idx, 1)
  if (activeBlockIndex.value >= contentBlocks.value.length) {
    activeBlockIndex.value = contentBlocks.value.length - 1
  }
  saveVersion('删除块')
}

// 上移块
const moveBlockUp = (idx) => {
  if (idx <= 0) return
  const blocks = contentBlocks.value
  const temp = blocks[idx]
  blocks[idx] = blocks[idx - 1]
  blocks[idx - 1] = temp
  activeBlockIndex.value = idx - 1
  saveVersion('上移块')
}

// 下移块
const moveBlockDown = (idx) => {
  if (idx >= contentBlocks.value.length - 1) return
  const blocks = contentBlocks.value
  const temp = blocks[idx]
  blocks[idx] = blocks[idx + 1]
  blocks[idx + 1] = temp
  activeBlockIndex.value = idx + 1
  saveVersion('下移块')
}

const aiBlockAction = async (action, idx) => {
  const block = contentBlocks.value[idx]
  if (!block || !block.content.trim()) {
    if (action !== 'generate') {
      ElMessage.warning('请先输入内容')
      return
    }
  }

  blockLoading.value = idx
  const actionLabels = {
    expand: '扩写', condense: '缩写', rewrite: '改写',
    example: '添加例子', generate: '生成段落', academic: '学术化'
  }

  addTimelineStep('DraftAgent', actionLabels[action], `处理第 ${idx + 1} 段`, 'running')

  try {
    const response = await axios.post(`${API_BASE}/blog/block-action`, {
      action,
      content: block.content,
      context: currentBlog.value?.title || '',
      style: currentBlog.value?.brief?.tone || 'tutorial'
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    block.content = response.data.result || block.content
    checkCitationNeeded(block)
    addTimelineStep('DraftAgent', actionLabels[action], '处理完成', 'completed')
    saveVersion(actionLabels[action])
  } catch (error) {
    ElMessage.error(`${actionLabels[action]}失败: ` + (error.response?.data?.detail || error.message))
    addTimelineStep('DraftAgent', actionLabels[action], '处理失败', 'error')
  } finally {
    blockLoading.value = -1
  }
}

// ==================== 块级 AI 操作增强 ====================
// 带预览的 AI 块操作（生成待应用方案）
const aiBlockActionWithPreview = async (action, idx) => {
  const block = contentBlocks.value[idx]
  if (!block || !block.content.trim()) {
    ElMessage.warning('请先输入内容')
    return
  }

  blockLoading.value = idx
  const actionLabels = {
    expand: '扩写', condense: '缩写', rewrite: '改写', academic: '学术化'
  }

  addTimelineStep('EditorActionAgent', actionLabels[action], `为第 ${idx + 1} 段生成方案`, 'running')

  try {
    // 调用新的 EditorAction API
    const endpoint = `/editor/action/${action}`
    const response = await axios.post(`${API_BASE}${endpoint}`, {
      block_id: block.id.toString(),
      content: block.content,
      instruction: actionLabels[action],
      context: {
        title: currentBlog.value?.title || '',
        audience: currentBlog.value?.brief?.audience || 'intermediate',
        tone: currentBlog.value?.brief?.tone || 'tutorial'
      }
    }, {
      headers: { Authorization: `Bearer ${getToken()}` },
      timeout: 60000
    })

    const actionData = response.data.action
    if (actionData) {
      // 设置待应用方案
      pendingAction.value = {
        ...actionData,
        targetBlockId: block.id,
        blockIndex: idx
      }
      addTimelineStep('EditorActionAgent', actionLabels[action], '方案已生成，等待确认', 'completed')
      ElMessage.success('AI 方案已生成，请查看并确认是否应用')
    }
  } catch (error) {
    ElMessage.error(`生成${actionLabels[action]}方案失败: ` + (error.response?.data?.detail || error.message))
    addTimelineStep('EditorActionAgent', actionLabels[action], '生成失败', 'error')
  } finally {
    blockLoading.value = -1
  }
}

// 切换块级 AI 弹窗
const toggleBlockAIPopover = (idx) => {
  if (showBlockAIPopover.value === idx) {
    showBlockAIPopover.value = -1
  } else {
    showBlockAIPopover.value = idx
    blockAIPrompt.value = ''
  }
}

// 执行块级 AI 问答
const executeBlockAI = async (idx) => {
  const block = contentBlocks.value[idx]
  if (!block) return

  if (!blockAIPrompt.value.trim()) {
    ElMessage.warning('请输入您的要求')
    return
  }

  blockAILoading.value = true
  addTimelineStep('BlockAIAssistant', 'Ask AI', blockAIPrompt.value.slice(0, 30) + '...', 'running')

  try {
    const response = await axios.post(`${API_BASE}/editor/action/ask-ai`, {
      block_id: block.id.toString(),
      content: block.content,
      prompt: blockAIPrompt.value,
      context: {
        title: currentBlog.value?.title || '',
        section: getBlockSection(idx),
        audience: currentBlog.value?.brief?.audience || 'intermediate',
        tone: currentBlog.value?.brief?.tone || 'tutorial'
      }
    }, {
      headers: { Authorization: `Bearer ${getToken()}` },
      timeout: 120000
    })

    const actions = response.data.actions || []
    if (actions.length > 0) {
      // 设置第一个动作为待应用方案
      pendingAction.value = {
        ...actions[0],
        targetBlockId: block.id,
        blockIndex: idx
      }
      // 保存其他动作
      pendingActions.value = actions.slice(1).map(a => ({
        ...a,
        targetBlockId: block.id,
        blockIndex: idx
      }))

      showBlockAIPopover.value = -1
      addTimelineStep('BlockAIAssistant', 'Ask AI', '方案已生成', 'completed')
      ElMessage.success(`AI 生成了 ${actions.length} 个修改方案`)
    } else {
      ElMessage.info('AI 认为当前内容无需修改')
      addTimelineStep('BlockAIAssistant', 'Ask AI', '无需修改', 'completed')
    }
  } catch (error) {
    ElMessage.error('AI 处理失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('BlockAIAssistant', 'Ask AI', '处理失败', 'error')
  } finally {
    blockAILoading.value = false
  }
}

// 获取块所在的章节标题
const getBlockSection = (idx) => {
  for (let i = idx - 1; i >= 0; i--) {
    if (contentBlocks.value[i].type === 'heading') {
      return contentBlocks.value[i].content
    }
  }
  return '未知章节'
}

// 应用待应用方案
const applyPendingAction = () => {
  if (!pendingAction.value) return

  const action = pendingAction.value
  const blockIdx = action.blockIndex

  if (blockIdx >= 0 && blockIdx < contentBlocks.value.length) {
    const block = contentBlocks.value[blockIdx]

    if (action.type === 'replace' && action.content) {
      block.content = action.content
      checkCitationNeeded(block)
      saveVersion(action.metadata?.description || 'AI修改')
      ElMessage.success('修改已应用')
      addTimelineStep('EditorAction', '应用修改', action.metadata?.description || '内容已更新', 'completed')
    } else if (action.type === 'insert' && action.content) {
      // 在当前块后插入新块
      const newBlock = {
        id: Date.now(),
        type: action.blockType || 'paragraph',
        content: action.content,
        citations: []
      }
      contentBlocks.value.splice(blockIdx + 1, 0, newBlock)
      saveVersion('插入新段落')
      ElMessage.success('新段落已插入')
    }
  }

  // 清除待应用方案，处理下一个
  if (pendingActions.value.length > 0) {
    pendingAction.value = pendingActions.value.shift()
  } else {
    pendingAction.value = null
  }
}

// 编辑后应用
const editPendingAction = () => {
  if (!pendingAction.value || !pendingAction.value.diff?.modified) return

  const blockIdx = pendingAction.value.blockIndex
  if (blockIdx >= 0 && blockIdx < contentBlocks.value.length) {
    // 将修改后的内容放入编辑框，让用户编辑
    contentBlocks.value[blockIdx].content = pendingAction.value.diff.modified
    ElMessage.info('内容已填入编辑框，请修改后手动保存')
  }

  pendingAction.value = null
  pendingActions.value = []
}

// 放弃待应用方案
const discardPendingAction = () => {
  pendingAction.value = null
  // 处理下一个方案
  if (pendingActions.value.length > 0) {
    pendingAction.value = pendingActions.value.shift()
    ElMessage.info('已切换到下一个方案')
  } else {
    ElMessage.info('已放弃修改方案')
  }
}

const showToneSelector = (idx) => {
  toneBlockIndex.value = idx
  showTonePopover.value = true
}

const changeTone = async (tone) => {
  showTonePopover.value = false
  if (toneBlockIndex.value >= 0) {
    await aiBlockAction('rewrite', toneBlockIndex.value)
  }
}

const executeAiCommand = async () => {
  if (!aiCommand.value.trim()) return

  const command = aiCommand.value.trim()
  aiCommand.value = ''

  addBlock('paragraph')
  const idx = contentBlocks.value.length - 1
  contentBlocks.value[idx].content = '正在生成...'

  blockLoading.value = idx
  addTimelineStep('DraftAgent', 'AI命令', command, 'running')

  try {
    const response = await axios.post(`${API_BASE}/blog/ai-generate`, {
      prompt: command,
      context: currentBlog.value?.title || '',
      style: currentBlog.value?.brief?.tone || 'tutorial'
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    contentBlocks.value[idx].content = response.data.content || ''
    checkCitationNeeded(contentBlocks.value[idx])
    addTimelineStep('DraftAgent', 'AI命令', '生成完成', 'completed')
    saveVersion('AI生成')
  } catch (error) {
    contentBlocks.value[idx].content = ''
    ElMessage.error('生成失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('DraftAgent', 'AI命令', '生成失败', 'error')
  } finally {
    blockLoading.value = -1
  }
}

const checkCitationNeeded = (block) => {
  // 检查是否包含需要引用的内容（数据、结论等）
  const patterns = [/\d+%/, /研究表明/, /据统计/, /数据显示/, /实验证明/]
  block.needsCitation = patterns.some(p => p.test(block.content)) && (!block.citations || block.citations.length === 0)
}

// ==================== 论文模式导航 ====================
// 切换论文模式
const togglePaperMode = () => {
  paperMode.value = !paperMode.value
  if (paperMode.value) {
    // 开启论文模式时，自动生成目录
    generateTocItems()
    ElMessage.success('已开启论文模式，可使用目录导航、文档搜索和问题定位功能')
  }
}

// 生成目录项（计算属性）
const tocItems = computed(() => {
  const items = []
  const counters = [0, 0, 0, 0]  // 支持4级标题

  contentBlocks.value.forEach((block, idx) => {
    if (block.type === 'heading') {
      const level = block.level || 2
      counters[level - 1]++
      // 重置下级计数器
      for (let i = level; i < 4; i++) {
        counters[i] = 0
      }

      // 生成编号
      const number = counters.slice(0, level).filter(n => n > 0).join('.')

      // 计算该章节的问题数
      const issueCount = documentIssues.value.filter(issue =>
        issue.blockIndex === idx ||
        (issue.sectionStart <= idx && issue.sectionEnd >= idx)
      ).length

      items.push({
        title: block.content,
        level: level,
        number: number,
        blockIndex: idx,
        issueCount: issueCount
      })
    }
  })

  return items
})

// 生成目录项（手动调用）
const generateTocItems = () => {
  // tocItems 是计算属性，会自动更新
}

// 滚动到指定块
const scrollToBlock = (blockIndex) => {
  setActiveBlock(blockIndex)
  // 滚动到对应的DOM元素
  nextTick(() => {
    const blockElements = document.querySelectorAll('.content-block-wrapper')
    if (blockElements[blockIndex]) {
      blockElements[blockIndex].scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  })
}

// 文档内搜索
const searchInDocument = () => {
  if (!documentSearch.value.trim()) {
    searchResults.value = []
    searchHighlightIndex.value = -1
    return
  }

  const query = documentSearch.value.toLowerCase()
  const results = []

  contentBlocks.value.forEach((block, idx) => {
    const content = block.content?.toLowerCase() || ''
    let startIndex = 0
    let matchIndex

    while ((matchIndex = content.indexOf(query, startIndex)) !== -1) {
      results.push({
        blockIndex: idx,
        matchIndex: matchIndex,
        context: block.content.substring(Math.max(0, matchIndex - 20), matchIndex + query.length + 20)
      })
      startIndex = matchIndex + 1
    }
  })

  searchResults.value = results
  searchHighlightIndex.value = results.length > 0 ? 0 : -1

  if (results.length > 0) {
    scrollToBlock(results[0].blockIndex)
  }
}

// 导航搜索结果
const navigateSearchResult = (direction) => {
  if (searchResults.value.length === 0) return

  searchHighlightIndex.value += direction
  if (searchHighlightIndex.value < 0) {
    searchHighlightIndex.value = searchResults.value.length - 1
  } else if (searchHighlightIndex.value >= searchResults.value.length) {
    searchHighlightIndex.value = 0
  }

  const result = searchResults.value[searchHighlightIndex.value]
  scrollToBlock(result.blockIndex)
}

// 运行文档审阅
const runDocumentReview = async () => {
  if (!currentBlog.value || contentBlocks.value.length === 0) {
    ElMessage.warning('请先创建文档内容')
    return
  }

  reviewingDocument.value = true
  addTimelineStep('ReviewerAgent', '文档审阅', '正在分析文档质量...', 'running')

  try {
    // 收集文档内容
    const paragraphs = contentBlocks.value
      .filter(b => b.type === 'paragraph' && b.content.trim())
      .map((b, idx) => ({ content: b.content, index: idx }))

    const response = await axios.post(`${API_BASE}/editor/action/review-document`, {
      title: currentBlog.value.title,
      summary: currentBlog.value.summary,
      blocks: contentBlocks.value,
      citations: citedSources.value
    }, {
      headers: { Authorization: `Bearer ${getToken()}` },
      timeout: 120000
    })

    // 解析审阅结果
    const issues = response.data.issues || []
    documentIssues.value = issues.map(issue => ({
      ...issue,
      blockIndex: issue.block_index ?? -1,
      sectionStart: issue.section_start ?? -1,
      sectionEnd: issue.section_end ?? -1
    }))

    // 更新质量指标
    if (response.data.quality_scores) {
      qualityMetrics.value = {
        structure: response.data.quality_scores.structure || 75,
        readability: response.data.quality_scores.readability || 80,
        citations: response.data.quality_scores.citations || 60,
        terminology: response.data.quality_scores.terminology || 70
      }
    }

    showIssuesPanel.value = true
    addTimelineStep('ReviewerAgent', '文档审阅', '审阅完成', 'completed', `发现 ${issues.length} 个问题`)
    ElMessage.success(`文档审阅完成，发现 ${issues.length} 个问题`)
  } catch (error) {
    ElMessage.error('文档审阅失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('ReviewerAgent', '文档审阅', '审阅失败', 'error')
  } finally {
    reviewingDocument.value = false
  }
}

// 导航到问题位置
const navigateToIssue = (issue) => {
  if (issue.blockIndex >= 0) {
    scrollToBlock(issue.blockIndex)
  }
}

// 获取问题严重程度类型
const getIssueSeverityType = (severity) => {
  const types = {
    'error': 'danger',
    'warning': 'warning',
    'info': 'info',
    'suggestion': 'success'
  }
  return types[severity] || 'info'
}

// 获取问题严重程度标签
const getIssueSeverityLabel = (severity) => {
  const labels = {
    'error': '错误',
    'warning': '警告',
    'info': '提示',
    'suggestion': '建议'
  }
  return labels[severity] || '提示'
}

// 自动修复问题
const autoFixIssue = async (issue, issueIndex) => {
  if (issue.blockIndex < 0) {
    ElMessage.warning('无法定位问题位置')
    return
  }

  addTimelineStep('FixerAgent', '自动修复', `修复: ${issue.message.slice(0, 30)}...`, 'running')

  try {
    const block = contentBlocks.value[issue.blockIndex]
    const response = await axios.post(`${API_BASE}/editor/action/fix-issue`, {
      block_id: block.id.toString(),
      content: block.content,
      issue: issue
    }, {
      headers: { Authorization: `Bearer ${getToken()}` },
      timeout: 60000
    })

    if (response.data.fixed_content) {
      block.content = response.data.fixed_content
      documentIssues.value.splice(issueIndex, 1)
      addTimelineStep('FixerAgent', '自动修复', '修复成功', 'completed')
      ElMessage.success('问题已自动修复')
      saveVersion('自动修复问题')
    }
  } catch (error) {
    ElMessage.error('自动修复失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('FixerAgent', '自动修复', '修复失败', 'error')
  }
}

// 忽略问题
const dismissIssue = (issueIndex) => {
  documentIssues.value.splice(issueIndex, 1)
  ElMessage.info('已忽略该问题')
}

// ==================== AI审稿功能 ====================
// 运行AI审稿
const runAIReview = async () => {
  if (!currentBlog.value || contentBlocks.value.length === 0) {
    ElMessage.warning('请先创建文档内容')
    return
  }

  if (!selectedJournal.value) {
    ElMessage.warning('请选择目标期刊或会议')
    return
  }

  reviewingPaper.value = true
  reviewResult.value = null
  addTimelineStep('ReviewerAgent', 'AI审稿', `按${getJournalLabel(selectedJournal.value)}标准审稿`, 'running')

  try {
    const response = await axios.post(`${API_BASE}/editor/action/ai-review`, {
      title: currentBlog.value.title,
      summary: currentBlog.value.summary,
      blocks: contentBlocks.value,
      citations: citedSources.value,
      target_journal: selectedJournal.value,
      custom_criteria: selectedJournal.value === 'custom' ? customReviewCriteria.value : ''
    }, {
      headers: { Authorization: `Bearer ${getToken()}` },
      timeout: 180000
    })

    reviewResult.value = response.data
    addTimelineStep('ReviewerAgent', 'AI审稿', '审稿完成', 'completed', `评分: ${response.data.overallScore}`)
    ElMessage.success('AI审稿完成')
  } catch (error) {
    ElMessage.error('AI审稿失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('ReviewerAgent', 'AI审稿', '审稿失败', 'error')
  } finally {
    reviewingPaper.value = false
  }
}

// 获取期刊标签
const getJournalLabel = (value) => {
  const journal = journalList.value.find(j => j.value === value)
  return journal ? journal.label : value
}

// 获取决定类型的标签样式
const getDecisionType = (decision) => {
  const types = {
    'Strong Accept': 'success',
    'Accept': 'success',
    'Weak Accept': '',
    'Borderline': 'warning',
    'Weak Reject': 'warning',
    'Reject': 'danger',
    'Strong Reject': 'danger'
  }
  return types[decision] || 'info'
}

// 获取分数颜色
const getScoreColor = (percentage) => {
  if (percentage >= 80) return '#67c23a'
  if (percentage >= 60) return '#e6a23c'
  if (percentage >= 40) return '#f56c6c'
  return '#909399'
}

// 获取维度标签
const getDimensionLabel = (dimension) => {
  const labels = {
    'novelty': '创新性 (Novelty)',
    'methodology': '方法论 (Methodology)',
    'experiments': '实验设计 (Experiments)',
    'presentation': '写作质量 (Presentation)',
    'related_work': '相关工作 (Related Work)',
    'impact': '影响力 (Impact)',
    'reproducibility': '可复现性 (Reproducibility)',
    'clarity': '清晰度 (Clarity)'
  }
  return labels[dimension] || dimension
}

// 获取建议优先级样式
const getSuggestionPriority = (priority) => {
  const types = { 'high': 'danger', 'medium': 'warning', 'low': 'info' }
  return types[priority] || 'info'
}

// 导航到指定块
const navigateToBlock = (blockIndex) => {
  showReviewDialog.value = false
  scrollToBlock(blockIndex)
}

// 导出审稿报告
const exportReviewReport = () => {
  if (!reviewResult.value) return

  const journal = getJournalLabel(selectedJournal.value)
  let report = `# AI审稿报告\n\n`
  report += `**目标期刊/会议:** ${journal}\n`
  report += `**审稿时间:** ${new Date().toLocaleString('zh-CN')}\n`
  report += `**文章标题:** ${currentBlog.value?.title || '未命名'}\n\n`

  report += `## 总体评价\n\n`
  report += `- **决定:** ${reviewResult.value.decision}\n`
  report += `- **总分:** ${reviewResult.value.overallScore}/100\n`
  report += `- **置信度:** ${reviewResult.value.confidence}/5\n\n`

  report += `## 分项评分\n\n`
  for (const [dim, score] of Object.entries(reviewResult.value.dimensions || {})) {
    report += `### ${getDimensionLabel(dim)}\n`
    report += `- **评分:** ${score.score}/10\n`
    report += `- **评语:** ${score.comment}\n\n`
  }

  report += `## 主要优点 (Strengths)\n\n`
  reviewResult.value.strengths?.forEach((s, i) => {
    report += `${i + 1}. ${s}\n`
  })
  report += '\n'

  report += `## 主要问题 (Weaknesses)\n\n`
  reviewResult.value.weaknesses?.forEach((w, i) => {
    report += `${i + 1}. **问题:** ${w.issue}\n`
    if (w.suggestion) report += `   - **建议:** ${w.suggestion}\n`
    report += '\n'
  })

  report += `## 修改建议 (Suggestions)\n\n`
  reviewResult.value.suggestions?.forEach((s, i) => {
    const priority = s.priority === 'high' ? '必须修改' : s.priority === 'medium' ? '建议修改' : '可选修改'
    report += `${i + 1}. [${priority}] **${s.category}:** ${s.content}\n`
    if (s.example) report += `   - 示例: ${s.example}\n`
    report += '\n'
  })

  if (reviewResult.value.journalFit) {
    report += `## 期刊匹配度分析\n\n`
    report += `- **匹配度:** ${reviewResult.value.journalFit.score}%\n`
    report += `- **分析:** ${reviewResult.value.journalFit.analysis}\n`
    if (reviewResult.value.journalFit.alternativeJournals?.length) {
      report += `- **推荐替代期刊:** ${reviewResult.value.journalFit.alternativeJournals.join(', ')}\n`
    }
  }

  // 下载报告
  const blob = new Blob([report], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `审稿报告_${currentBlog.value?.title || '文档'}_${Date.now()}.md`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)

  ElMessage.success('审稿报告已导出')
}

// 一键应用审稿建议
const applyReviewSuggestions = async () => {
  if (!reviewResult.value || !reviewResult.value.weaknesses?.length) {
    ElMessage.info('没有需要修复的问题')
    return
  }

  const highPriorityIssues = reviewResult.value.weaknesses.filter(w => w.blockIndex >= 0)
  if (highPriorityIssues.length === 0) {
    ElMessage.info('没有可定位的具体问题')
    return
  }

  ElMessageBox.confirm(
    `将尝试自动修复 ${highPriorityIssues.length} 个可定位的问题，是否继续？`,
    '确认应用建议',
    { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' }
  ).then(async () => {
    showReviewDialog.value = false
    addTimelineStep('FixerAgent', '应用审稿建议', `修复 ${highPriorityIssues.length} 个问题`, 'running')

    let fixedCount = 0
    for (const issue of highPriorityIssues) {
      try {
        const block = contentBlocks.value[issue.blockIndex]
        if (!block) continue

        const response = await axios.post(`${API_BASE}/editor/action/fix-issue`, {
          block_id: block.id.toString(),
          content: block.content,
          issue: { message: issue.issue, suggestion: issue.suggestion, category: 'review' }
        }, {
          headers: { Authorization: `Bearer ${getToken()}` },
          timeout: 60000
        })

        if (response.data.fixed_content) {
          block.content = response.data.fixed_content
          fixedCount++
        }
      } catch (e) {
        console.error('修复问题失败:', e)
      }
    }

    addTimelineStep('FixerAgent', '应用审稿建议', '修复完成', 'completed', `成功修复 ${fixedCount}/${highPriorityIssues.length} 个问题`)
    ElMessage.success(`成功修复 ${fixedCount} 个问题`)
    saveVersion('应用审稿建议')
  }).catch(() => {})
}

// ==================== 预览和内容 ====================
const togglePreviewMode = () => {
  previewMode.value = !previewMode.value
}

const getFullContent = () => {
  let content = `# ${currentBlog.value?.title || '无标题'}\n\n`
  if (currentBlog.value?.summary) {
    content += `> ${currentBlog.value.summary}\n\n`
  }

  contentBlocks.value.forEach(block => {
    switch (block.type) {
      case 'heading':
        content += `${'#'.repeat(block.level || 2)} ${block.content}\n\n`
        break
      case 'paragraph':
        content += `${block.content}\n\n`
        break
      case 'code':
        content += `\`\`\`\n${block.content}\n\`\`\`\n\n`
        break
      case 'quote':
        content += `> ${block.content}\n\n`
        break
      case 'list':
        block.content.split('\n').forEach(item => {
          if (item.trim()) content += `- ${item.trim()}\n`
        })
        content += '\n'
        break
    }

    // 添加脚注
    if (block.citations && block.citations.length > 0) {
      block.citations.forEach(cite => {
        content += `[^${getCitationIndex(cite)}]`
      })
      content += '\n\n'
    }
  })

  // 添加参考文献
  if (citedSources.value.length > 0) {
    content += '\n## 参考文献\n\n'
    citedSources.value.forEach((cite, idx) => {
      content += `[^${idx + 1}]: ${cite.source}${cite.page ? `, 第${cite.page}页` : ''}\n`
    })
  }

  return content
}

const renderMarkdown = (text) => {
  if (!text) return ''
  const html = md.render(text)
  return DOMPurify.sanitize(html)
}

// ==================== 标题生成 ====================
const generateTitle = async () => {
  if (!currentBlog.value) return

  generatingTitle.value = true
  addTimelineStep('PolishAgent', '生成标题', '分析内容，生成标题', 'running')

  try {
    const content = getFullContent()
    const response = await axios.post(`${API_BASE}/blog/generate-title`, {
      content: content.slice(0, 2000),
      style: currentBlog.value.brief?.tone || 'tutorial'
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    currentBlog.value.title = response.data.title || currentBlog.value.title
    addTimelineStep('PolishAgent', '生成标题', '标题生成完成', 'completed')
    saveVersion('生成标题')
  } catch (error) {
    ElMessage.error('生成标题失败')
    addTimelineStep('PolishAgent', '生成标题', '生成失败', 'error')
  } finally {
    generatingTitle.value = false
  }
}

// ==================== AI 助手 ====================
const aiAction = async (action) => {
  if (!currentBlog.value) {
    ElMessage.warning('请先创建博客')
    return
  }

  aiLoading.value = action
  const actionLabels = {
    outline: '生成大纲', draft: '生成草稿', polish: '润色全文',
    seo: 'SEO优化', summary: '生成摘要', examples: '补充例子'
  }

  addTimelineStep('AIAssistant', actionLabels[action], '处理中...', 'running')

  try {
    const response = await axios.post(`${API_BASE}/blog/ai-action`, {
      action,
      content: getFullContent(),
      brief: currentBlog.value.brief
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    // 根据action处理响应
    if (action === 'outline') {
      outlineData.value = response.data.outline || []
      showOutlinePanel.value = true
    } else if (action === 'draft') {
      // 解析草稿为块
      parseContentToBlocks(response.data.content)
    } else if (action === 'summary') {
      currentBlog.value.summary = response.data.summary
    } else {
      // 其他操作更新内容
      if (response.data.content) {
        parseContentToBlocks(response.data.content)
      }
    }

    addTimelineStep('AIAssistant', actionLabels[action], '完成', 'completed')
    saveVersion(actionLabels[action])
    ElMessage.success(`${actionLabels[action]}完成`)
  } catch (error) {
    ElMessage.error(`${actionLabels[action]}失败: ` + (error.response?.data?.detail || error.message))
    addTimelineStep('AIAssistant', actionLabels[action], '失败', 'error')
  } finally {
    aiLoading.value = ''
  }
}

const parseContentToBlocks = (content) => {
  // 简单解析Markdown内容为块
  const lines = content.split('\n')
  const blocks = []
  let currentParagraph = ''

  lines.forEach(line => {
    if (line.startsWith('# ') || line.startsWith('## ') || line.startsWith('### ')) {
      if (currentParagraph.trim()) {
        blocks.push({ id: Date.now() + Math.random(), type: 'paragraph', content: currentParagraph.trim(), citations: [] })
        currentParagraph = ''
      }
      const level = line.match(/^#+/)[0].length
      blocks.push({ id: Date.now() + Math.random(), type: 'heading', level, content: line.replace(/^#+\s*/, ''), citations: [] })
    } else if (line.startsWith('```')) {
      if (currentParagraph.trim()) {
        blocks.push({ id: Date.now() + Math.random(), type: 'paragraph', content: currentParagraph.trim(), citations: [] })
        currentParagraph = ''
      }
    } else if (line.startsWith('> ')) {
      if (currentParagraph.trim()) {
        blocks.push({ id: Date.now() + Math.random(), type: 'paragraph', content: currentParagraph.trim(), citations: [] })
        currentParagraph = ''
      }
      blocks.push({ id: Date.now() + Math.random(), type: 'quote', content: line.replace(/^>\s*/, ''), citations: [] })
    } else if (line.trim()) {
      currentParagraph += line + '\n'
    } else if (currentParagraph.trim()) {
      blocks.push({ id: Date.now() + Math.random(), type: 'paragraph', content: currentParagraph.trim(), citations: [] })
      currentParagraph = ''
    }
  })

  if (currentParagraph.trim()) {
    blocks.push({ id: Date.now() + Math.random(), type: 'paragraph', content: currentParagraph.trim(), citations: [] })
  }

  contentBlocks.value = blocks
}

const sendAiChat = async () => {
  if (!aiChatInput.value.trim()) return

  const userMessage = aiChatInput.value.trim()
  aiMessages.value.push({ role: 'user', content: userMessage })
  aiChatInput.value = ''
  aiChatLoading.value = true

  try {
    // 根据模式选择不同的接口
    const endpoint = generateBlocksMode.value ? '/blog/ai-chat-with-blocks' : '/blog/ai-chat'
    const response = await axios.post(`${API_BASE}${endpoint}`, {
      message: userMessage,
      context: getFullContent().slice(0, 3000),
      brief: currentBlog.value?.brief,
      generate_blocks: generateBlocksMode.value
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    // 构建消息对象
    const assistantMessage = {
      role: 'assistant',
      content: response.data.reply
    }

    // 如果返回了内容块，添加到消息中
    if (response.data.blocks && response.data.blocks.length > 0) {
      assistantMessage.blocks = response.data.blocks
      assistantMessage.can_apply = response.data.can_apply
    }

    aiMessages.value.push(assistantMessage)
  } catch (error) {
    console.error('AI对话错误:', error)
    const errorMsg = error.response?.data?.detail || error.message || '未知错误'
    aiMessages.value.push({ role: 'assistant', content: `抱歉，处理请求时出错了: ${errorMsg}` })
  } finally {
    aiChatLoading.value = false
  }
}

// 将AI生成的内容块应用到编辑器
const applyBlocksToEditor = (blocks, mode = 'append') => {
  if (!blocks || blocks.length === 0) {
    ElMessage.warning('没有可应用的内容块')
    return
  }

  // 确保每个块都有唯一ID和必要字段
  const processedBlocks = blocks.map((block, index) => ({
    id: block.id || `block_${Date.now()}_${index}`,
    type: block.type || 'paragraph',
    content: block.content || '',
    level: block.level || 2,
    language: block.language || '',
    citations: block.citations || [],
    needsCitation: false
  }))

  if (mode === 'replace') {
    // 替换模式：清空现有内容，用新内容替换
    contentBlocks.value = processedBlocks
    ElMessage.success(`已替换正文，共 ${processedBlocks.length} 个内容块`)
  } else {
    // 追加模式：在现有内容后追加
    contentBlocks.value.push(...processedBlocks)
    ElMessage.success(`已追加 ${processedBlocks.length} 个内容块到正文`)
  }

  // 保存版本历史
  saveVersion(mode === 'replace' ? '应用AI生成内容(替换)' : '应用AI生成内容(追加)')
}

// ==================== 时间线辅助函数 ====================
const addTimelineStep = (agent, action, detail, status, result = '') => {
  agentTimeline.value.push({
    agent,
    action,
    detail,
    status,
    result,
    time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  })
}

const getTimelineType = (status) => {
  const types = { completed: 'success', running: 'primary', pending: 'info', error: 'danger' }
  return types[status] || 'info'
}

const getAgentTagType = (agent) => {
  const types = {
    'KnowledgeAgent': 'success', 'OutlineAgent': 'warning', 'DraftAgent': '',
    'PolishAgent': 'info', 'AIAssistant': 'danger'
  }
  return types[agent] || ''
}

// ==================== 版本历史 ====================
const saveVersion = (action) => {
  versionHistory.value.unshift({
    id: Date.now(),
    time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }),
    date: new Date().toLocaleDateString('zh-CN'),
    action,
    summary: `${contentBlocks.value.length} 个块, ${citedSources.value.length} 个引用`,
    content: JSON.stringify({
      blocks: contentBlocks.value,
      title: currentBlog.value?.title,
      summary: currentBlog.value?.summary,
      citations: citedSources.value,
      outline: outlineData.value
    }),
    wordCount: getWordCount(),
    isSnapshot: false
  })
  // 只保留最近30个版本
  if (versionHistory.value.length > 30) {
    versionHistory.value = versionHistory.value.slice(0, 30)
  }
  // 标记为未保存
  markAsUnsaved()
}

// 创建快照（手动保存点）
const createSnapshot = (name = '') => {
  const snapshotName = name || `快照 ${new Date().toLocaleString('zh-CN')}`
  versionHistory.value.unshift({
    id: Date.now(),
    time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }),
    date: new Date().toLocaleDateString('zh-CN'),
    action: snapshotName,
    summary: `${contentBlocks.value.length} 个块, ${citedSources.value.length} 个引用`,
    content: JSON.stringify({
      blocks: contentBlocks.value,
      title: currentBlog.value?.title,
      summary: currentBlog.value?.summary,
      citations: citedSources.value,
      outline: outlineData.value
    }),
    wordCount: getWordCount(),
    isSnapshot: true
  })
  ElMessage.success('快照已创建')
}

// 获取字数统计
const getWordCount = () => {
  let count = 0
  contentBlocks.value.forEach(block => {
    if (block.content) {
      // 中文字符计数
      const chineseChars = (block.content.match(/[\u4e00-\u9fa5]/g) || []).length
      // 英文单词计数
      const englishWords = (block.content.match(/[a-zA-Z]+/g) || []).length
      count += chineseChars + englishWords
    }
  })
  return count
}

// ==================== 保存功能 ====================
// 计算内容哈希（用于检测变化）
const calculateContentHash = () => {
  const content = JSON.stringify({
    blocks: contentBlocks.value,
    title: currentBlog.value?.title,
    summary: currentBlog.value?.summary,
    citations: citedSources.value
  })
  // 简单哈希
  let hash = 0
  for (let i = 0; i < content.length; i++) {
    const char = content.charCodeAt(i)
    hash = ((hash << 5) - hash) + char
    hash = hash & hash
  }
  return hash.toString()
}

// 标记为未保存
const markAsUnsaved = () => {
  const newHash = calculateContentHash()
  if (newHash !== contentHash.value) {
    saveStatus.value = 'unsaved'
  }
}

// 获取保存状态文本
const getSaveStatusText = () => {
  switch (saveStatus.value) {
    case 'saving': return '保存中...'
    case 'saved': return '已保存'
    case 'unsaved': return '未保存'
    default: return '草稿'
  }
}

// 获取保存状态提示
const getSaveStatusTooltip = () => {
  if (lastSavedAt.value) {
    const timeStr = new Date(lastSavedAt.value).toLocaleString('zh-CN')
    return `上次保存: ${timeStr}`
  }
  return '尚未保存'
}

// 保存博客
const saveBlog = async () => {
  if (!currentBlog.value) return

  saving.value = true
  saveStatus.value = 'saving'

  try {
    const blogData = {
      id: currentBlog.value.id,
      title: currentBlog.value.title,
      summary: currentBlog.value.summary,
      brief: currentBlog.value.brief,
      blocks: contentBlocks.value,
      citations: citedSources.value,
      outline: outlineData.value,
      wordCount: getWordCount(),
      updatedAt: new Date().toISOString()
    }

    // 保存到本地存储
    const savedBlogs = JSON.parse(localStorage.getItem('savedBlogs') || '{}')
    savedBlogs[currentBlog.value.id] = blogData
    localStorage.setItem('savedBlogs', JSON.stringify(savedBlogs))

    // 更新状态
    contentHash.value = calculateContentHash()
    lastSavedAt.value = Date.now()
    saveStatus.value = 'saved'

    addTimelineStep('SaveAgent', '保存文档', '文档已保存到本地', 'completed')
    ElMessage.success('保存成功')
  } catch (error) {
    saveStatus.value = 'unsaved'
    ElMessage.error('保存失败: ' + error.message)
    addTimelineStep('SaveAgent', '保存文档', '保存失败', 'error')
  } finally {
    saving.value = false
  }
}

// 处理保存命令
const handleSaveCommand = (command) => {
  switch (command) {
    case 'saveAs':
      showSaveAsDialog()
      break
    case 'snapshot':
      createSnapshot()
      break
    case 'export':
      openExportDialog()
      break
  }
}

// 显示另存为对话框
const showSaveAsDialog = () => {
  ElMessageBox.prompt('请输入新文档名称', '另存为', {
    confirmButtonText: '保存',
    cancelButtonText: '取消',
    inputValue: currentBlog.value?.title || '新文档'
  }).then(({ value }) => {
    if (value) {
      // 创建新文档副本
      const newBlog = {
        ...currentBlog.value,
        id: Date.now(),
        title: value,
        createdAt: new Date()
      }
      currentBlog.value = newBlog
      saveBlog()
    }
  }).catch(() => {})
}

// 显示简单导出对话框（Markdown/JSON二选一）
const showSimpleExportDialog = () => {
  ElMessageBox.confirm(
    '选择导出格式',
    '导出文档',
    {
      distinguishCancelAndClose: true,
      confirmButtonText: 'Markdown',
      cancelButtonText: 'JSON',
      type: 'info'
    }
  ).then(() => {
    exportAsMarkdown()
  }).catch((action) => {
    if (action === 'cancel') {
      exportAsJSON()
    }
  })
}

// 导出为Markdown
const exportAsMarkdown = () => {
  const content = getFullContent()
  const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${currentBlog.value?.title || '文档'}.md`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
  ElMessage.success('Markdown导出成功')
}

// 导出为JSON
const exportAsJSON = () => {
  const data = {
    title: currentBlog.value?.title,
    summary: currentBlog.value?.summary,
    brief: currentBlog.value?.brief,
    blocks: contentBlocks.value,
    citations: citedSources.value,
    outline: outlineData.value,
    exportedAt: new Date().toISOString()
  }
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${currentBlog.value?.title || '文档'}.json`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
  ElMessage.success('JSON导出成功')
}

// ==================== 高级导出功能 ====================
// 执行导出
const executeExport = async () => {
  if (!currentBlog.value) {
    ElMessage.warning('请先创建文档')
    return
  }

  exporting.value = true
  addTimelineStep('ExportAgent', '导出文档', `导出为 ${exportForm.value.format.toUpperCase()}`, 'running')

  try {
    const exportData = {
      title: currentBlog.value.title || '未命名文档',
      author: exportForm.value.author || '',
      summary: currentBlog.value.summary || '',
      blocks: contentBlocks.value,
      citations: citedSources.value,
      citation_style: exportForm.value.citationStyle,
      template: exportForm.value.latexTemplate
    }

    let response
    let filename
    let mimeType

    switch (exportForm.value.format) {
      case 'markdown':
        response = await axios.post(`${API_BASE}/export/markdown`, exportData, {
          headers: { Authorization: `Bearer ${getToken()}` },
          responseType: 'blob'
        })
        filename = `${exportData.title}.md`
        mimeType = 'text/markdown'
        break

      case 'html':
        response = await axios.post(`${API_BASE}/export/html`, exportData, {
          headers: { Authorization: `Bearer ${getToken()}` },
          responseType: 'blob'
        })
        filename = `${exportData.title}.html`
        mimeType = 'text/html'
        break

      case 'word':
        response = await axios.post(`${API_BASE}/export/word`, exportData, {
          headers: { Authorization: `Bearer ${getToken()}` },
          responseType: 'blob'
        })
        filename = `${exportData.title}.docx`
        mimeType = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        break

      case 'latex':
        response = await axios.post(`${API_BASE}/export/latex`, exportData, {
          headers: { Authorization: `Bearer ${getToken()}` },
          responseType: 'blob'
        })
        filename = `${exportData.title}.tex`
        mimeType = 'application/x-latex'
        break

      default:
        throw new Error('不支持的导出格式')
    }

    // 下载文件
    const blob = new Blob([response.data], { type: mimeType })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)

    showExportDialog.value = false
    addTimelineStep('ExportAgent', '导出文档', '导出成功', 'completed', filename)
    ElMessage.success(`${exportForm.value.format.toUpperCase()} 导出成功`)
  } catch (error) {
    ElMessage.error('导出失败: ' + (error.response?.data?.detail || error.message))
    addTimelineStep('ExportAgent', '导出文档', '导出失败', 'error')
  } finally {
    exporting.value = false
  }
}

// 打开导出对话框
const openExportDialog = () => {
  if (!currentBlog.value) {
    ElMessage.warning('请先创建文档')
    return
  }
  showExportDialog.value = true
}

// 自动保存
const setupAutoSave = () => {
  if (autoSaveTimer.value) {
    clearInterval(autoSaveTimer.value)
  }
  // 每60秒自动保存一次（如果有变化）
  autoSaveTimer.value = setInterval(() => {
    if (currentBlog.value && saveStatus.value === 'unsaved') {
      saveBlog()
    }
  }, 60000)
}

// 监听内容变化
watch([contentBlocks, () => currentBlog.value?.title, () => currentBlog.value?.summary], () => {
  if (currentBlog.value) {
    markAsUnsaved()
  }
}, { deep: true })

// 获取快照数量
const getSnapshotCount = () => {
  return versionHistory.value.filter(v => v.isSnapshot).length
}

const previewVersion = (ver) => {
  ElMessage.info(`预览版本: ${ver.time} - ${ver.action}`)
}

const diffVersion = (ver) => {
  const currentContent = getFullContent()
  const oldData = JSON.parse(ver.content)
  diffOldContent.value = `<pre>${JSON.stringify(oldData, null, 2)}</pre>`
  diffNewContent.value = `<pre>${currentContent}</pre>`
  showDiffDialog.value = true
}

const rollbackVersion = (ver) => {
  ElMessageBox.confirm('确定要回滚到此版本吗？当前内容将被覆盖。', '确认回滚', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    const data = JSON.parse(ver.content)
    contentBlocks.value = data.blocks || []
    if (currentBlog.value) {
      currentBlog.value.title = data.title || ''
      currentBlog.value.summary = data.summary || ''
    }
    ElMessage.success('已回滚到选定版本')
    saveVersion('回滚')
  }).catch(() => {})
}

// ==================== 质量面板辅助函数 ====================
const getProgressColor = (percentage) => {
  if (percentage >= 80) return '#67c23a'
  if (percentage >= 60) return '#e6a23c'
  return '#f56c6c'
}

// 获取已引用段落数量
const getCitedParagraphCount = () => {
  return contentBlocks.value.filter(block =>
    block.citations && block.citations.length > 0
  ).length
}

// 获取待引用声明数量
const getUncitedClaimCount = () => {
  return contentBlocks.value.filter(block =>
    block.type === 'paragraph' &&
    block.needsCitation &&
    (!block.citations || block.citations.length === 0)
  ).length
}

// 获取来源多样性
const getSourceDiversity = () => {
  const sources = new Set()
  citedSources.value.forEach(cite => {
    const paper = cite.paper || cite
    if (paper.source) {
      sources.add(paper.source)
    }
  })
  return sources.size
}

// 获取来源分布
const getSourceDistribution = () => {
  const distribution = {}
  citedSources.value.forEach(cite => {
    const paper = cite.paper || cite
    const source = paper.source || '知识库'
    distribution[source] = (distribution[source] || 0) + 1
  })
  return distribution
}

// 获取来源颜色
const getSourceColor = (source) => {
  const colors = {
    'semantic_scholar': '#667eea',
    'openalex': '#f56c6c',
    'arxiv': '#e6a23c',
    'crossref': '#67c23a',
    '知识库': '#909399'
  }
  return colors[source] || '#409eff'
}

// 获取年份分布
const getYearDistribution = () => {
  const distribution = {}
  citedSources.value.forEach(cite => {
    const paper = cite.paper || cite
    let year = '未知'
    if (paper.issued) {
      if (paper.issued['date-parts'] && paper.issued['date-parts'][0]) {
        year = paper.issued['date-parts'][0][0]
      } else if (paper.issued.year) {
        year = paper.issued.year
      }
    }
    distribution[year] = (distribution[year] || 0) + 1
  })
  return distribution
}

// 获取年份标签类型
const getYearTagType = (year) => {
  const currentYear = new Date().getFullYear()
  const yearNum = parseInt(year)
  if (isNaN(yearNum)) return 'info'
  if (currentYear - yearNum <= 2) return 'success'  // 近2年
  if (currentYear - yearNum <= 5) return ''         // 近5年
  return 'warning'                                   // 较旧
}

// 获取引用覆盖率
const getCitationCoverageRate = () => {
  const paragraphs = contentBlocks.value.filter(b => b.type === 'paragraph' && b.content.trim())
  if (paragraphs.length === 0) return 100

  // 计算需要引用的段落中已有引用的比例
  let needsCitation = 0
  let hasCitation = 0

  paragraphs.forEach((block, idx) => {
    const status = getBlockCitationStatus(block, idx)
    if (status === 'needs_citation') {
      needsCitation++
    } else if (status === 'sufficient') {
      hasCitation++
    }
  })

  const totalNeedingCitation = needsCitation + hasCitation
  if (totalNeedingCitation === 0) return 100

  return Math.round((hasCitation / totalNeedingCitation) * 100)
}

// 覆盖率颜色渐变
const getCoverageColor = (percentage) => {
  if (percentage >= 80) return '#67c23a'
  if (percentage >= 60) return '#e6a23c'
  if (percentage >= 40) return '#f56c6c'
  return '#909399'
}

// 获取引用充足的段落数
const getSufficientParagraphCount = () => {
  return contentBlocks.value.filter((block, idx) => {
    if (block.type !== 'paragraph' || !block.content.trim()) return false
    return getBlockCitationStatus(block, idx) === 'sufficient'
  }).length
}

// 获取需要引用的段落数
const getNeedsCitationCount = () => {
  return contentBlocks.value.filter((block, idx) => {
    if (block.type !== 'paragraph' || !block.content.trim()) return false
    return getBlockCitationStatus(block, idx) === 'needs_citation'
  }).length
}

// 获取观点段落数
const getOpinionParagraphCount = () => {
  return contentBlocks.value.filter((block, idx) => {
    if (block.type !== 'paragraph' || !block.content.trim()) return false
    return getBlockCitationStatus(block, idx) === 'opinion'
  }).length
}

// ==================== Brief 创建博客 ====================
const createBlogFromBrief = async () => {
  creatingBlog.value = true
  addTimelineStep('Orchestrator', '创建博客', '初始化博客工作台', 'running')

  try {
    // 创建新博客对象
    currentBlog.value = {
      id: Date.now(),
      title: briefForm.value.topic || '新博客',
      summary: '',
      brief: { ...briefForm.value },
      createdAt: new Date()
    }

    // 初始化内容块
    contentBlocks.value = [
      { id: Date.now(), type: 'heading', level: 2, content: '引言', citations: [] },
      { id: Date.now() + 1, type: 'paragraph', content: '', citations: [] }
    ]

    // 如果选择了对话来源，获取对话内容
    if (briefForm.value.sourceType === 'chat' && briefForm.value.sourceId) {
      addTimelineStep('KnowledgeAgent', '获取对话', '加载对话记录', 'running')
      try {
        const response = await axios.get(`${API_BASE}/chat/session/${briefForm.value.sourceId}`, {
          headers: { Authorization: `Bearer ${getToken()}` }
        })
        // 将对话内容作为参考
        if (response.data.messages) {
          const chatContent = response.data.messages.map(m => `${m.role}: ${m.content}`).join('\n')
          contentBlocks.value.push({
            id: Date.now() + 2,
            type: 'paragraph',
            content: `基于对话内容:\n${chatContent.slice(0, 500)}...`,
            citations: []
          })
        }
        addTimelineStep('KnowledgeAgent', '获取对话', '对话加载完成', 'completed')
      } catch (e) {
        addTimelineStep('KnowledgeAgent', '获取对话', '加载失败', 'error')
      }
    }

    showBriefDialog.value = false

    // 清空AI对话历史
    aiMessages.value = []

    addTimelineStep('Orchestrator', '创建博客', '博客创建完成', 'completed')
    saveVersion('创建博客')
    ElMessage.success('博客创建成功，开始写作吧！')
  } catch (error) {
    ElMessage.error('创建博客失败')
    addTimelineStep('Orchestrator', '创建博客', '创建失败', 'error')
  } finally {
    creatingBlog.value = false
  }
}
</script>

<style scoped>
.blog-studio {
  min-height: calc(100vh - 60px);
  background: #f5f7fa;
  padding: 20px;
  display: flex;
  flex-direction: column;
  /* 允许页面滚动 */
  overflow-y: auto;
}

/* 顶部标题区 */
.studio-header {
  flex: 0 0 auto;
  margin-bottom: 20px;
}

.header-main {
  display: flex;
  justify-content: space-between;
  align-items: center;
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
  font-size: 24px;
}

.title-icon { font-size: 28px; }

.studio-subtitle {
  margin: 0;
  opacity: 0.9;
  font-size: 14px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

/* 保存状态指示器 */
.save-status {
  display: flex;
  align-items: center;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 16px;
  font-size: 12px;
  transition: all 0.3s;
}

.status-indicator.draft {
  background: rgba(255, 255, 255, 0.2);
  color: rgba(255, 255, 255, 0.8);
}

.status-indicator.unsaved {
  background: rgba(230, 162, 60, 0.2);
  color: #e6a23c;
  animation: pulse-unsaved 2s infinite;
}

.status-indicator.saving {
  background: rgba(64, 158, 255, 0.2);
  color: #409eff;
}

.status-indicator.saved {
  background: rgba(103, 194, 58, 0.2);
  color: #67c23a;
}

.status-text {
  font-weight: 500;
}

@keyframes pulse-unsaved {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}

/* Brief 卡片 */
.brief-card {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 12px 20px;
  background: #fff;
  border-radius: 8px;
  margin-top: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.brief-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.brief-label {
  font-size: 12px;
  color: #909399;
}

/* 三栏主内容区 */
.studio-content {
  flex: 1;
  display: flex;
  gap: 16px;
  /* 允许内容撑开高度 */
  min-height: 600px;
}

/* 左侧来源面板 */
.sources-panel {
  width: 300px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  position: sticky;
  top: 20px;
  /* 移除高度限制，让内容自然撑开 */
  max-height: none;
  overflow: visible;
  transition: width 0.3s;
  align-self: flex-start;
}

.sources-panel.collapsed { width: 40px; }

.panel-toggle {
  position: absolute;
  right: -12px;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 48px;
  background: #fff;
  border-radius: 0 12px 12px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.1);
  z-index: 10;
}

.panel-toggle:hover { background: #f5f7fa; }

.panel-content {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  padding: 16px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.panel-header h3 {
  margin: 0;
  font-size: 15px;
  display: flex;
  align-items: center;
  gap: 6px;
}

/* 来源搜索 */
.source-search { margin-bottom: 12px; }

.source-tabs { flex: 1; overflow: hidden; }

.source-list {
  max-height: 300px;
  overflow-y: auto;
}

.source-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 30px;
  color: #909399;
}

.source-item {
  padding: 10px;
  margin-bottom: 8px;
  background: #f9fafb;
  border-radius: 8px;
  border-left: 3px solid #dcdfe6;
  transition: all 0.2s;
}

.source-item:hover { background: #f0f2f5; }
.source-item.cited { border-left-color: #67c23a; background: #f0f9eb; }

.source-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.source-title {
  flex: 1;
  font-weight: 600;
  font-size: 12px;
  color: #303133;
}

.cited-icon { color: #67c23a; }

.source-snippet {
  font-size: 12px;
  color: #606266;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.source-meta {
  margin-top: 6px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
  color: #909399;
}

/* 已引用区域 */
.cited-section { margin-top: 16px; }

.section-header h4 {
  margin: 0 0 8px 0;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.cited-list { max-height: 150px; overflow-y: auto; }

.cited-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  background: #f0f9eb;
  border-radius: 4px;
  margin-bottom: 4px;
  font-size: 12px;
}

.cite-number {
  color: #67c23a;
  font-weight: 600;
}

.cite-source {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 外部论文搜索区域 */
.external-papers-section {
  padding: 8px 0;
}

.paper-search-box {
  margin-bottom: 12px;
}

.paper-search-options {
  margin-top: 8px;
  display: flex;
  gap: 8px;
}

.paper-search-options .el-checkbox {
  margin-right: 0;
}

.paper-results {
  max-height: 400px;
  overflow-y: auto;
}

.paper-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.paper-item {
  padding: 10px;
  background: #f9fafb;
  border-radius: 8px;
  border-left: 3px solid #409eff;
  cursor: pointer;
  transition: all 0.2s;
}

.paper-item:hover {
  background: #ecf5ff;
  border-left-color: #66b1ff;
}

.paper-title {
  font-weight: 600;
  font-size: 13px;
  color: #303133;
  line-height: 1.4;
  margin-bottom: 4px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.paper-authors {
  font-size: 11px;
  color: #606266;
  margin-bottom: 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.paper-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11px;
  color: #909399;
  flex-wrap: wrap;
}

.paper-meta .citation-count {
  display: flex;
  align-items: center;
  gap: 2px;
}

.paper-actions {
  margin-top: 8px;
  display: flex;
  gap: 8px;
}

/* 中间编辑器面板 */
.editor-panel {
  flex: 1;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  /* 允许内容撑开高度，不限制最大高度 */
  min-height: 600px;
  min-width: 0;
  position: relative;
}

/* 编辑器工具栏 */
.editor-toolbar {
  flex: 0 0 auto;
  padding: 12px 16px;
  border-bottom: 1px solid #e4e7ed;
  background: #fff;
  z-index: 10;
}

.toolbar-buttons {
  display: flex;
  align-items: center;
  gap: 8px;
  white-space: nowrap;
}

.toolbar-scrollbar {
  width: 100%;
}

.toolbar-scrollbar :deep(.el-scrollbar__wrap) {
  overflow-x: auto;
  overflow-y: hidden;
}

.toolbar-scrollbar :deep(.el-scrollbar__view) {
  display: inline-block;
  min-width: 100%;
}

.outline-tree {
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  max-height: 300px;
  overflow-y: auto;
}

/* 浮动大纲面板 */
.floating-outline-panel {
  position: absolute;
  width: 320px;
  max-height: 500px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
  z-index: 100;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.outline-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  cursor: move;
  user-select: none;
}

.outline-panel-header h4 {
  margin: 0;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.outline-panel-header .el-button {
  color: #fff;
}

.outline-panel-content {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.outline-node {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
}

.node-title { font-size: 13px; }

.node-stats {
  display: flex;
  align-items: center;
  gap: 6px;
}

.node-actions {
  display: flex;
  gap: 2px;
}

.lock-icon { color: #909399; font-size: 12px; }

/* 大纲操作按钮 */
.outline-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #e4e7ed;
}

/* 大纲应用对话框 */
.apply-outline-dialog {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.apply-outline-dialog .outline-preview {
  background: #f9fafb;
  border-radius: 8px;
  padding: 12px;
}

.apply-outline-dialog .outline-preview h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.apply-outline-dialog .preview-tree {
  max-height: 200px;
  overflow-y: auto;
}

.apply-outline-dialog .preview-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 0;
  font-size: 13px;
  color: #606266;
}

.apply-outline-dialog .preview-item.level-1 {
  font-weight: 600;
  color: #303133;
}

.apply-outline-dialog .preview-item.level-2 {
  margin-left: 24px;
  font-weight: normal;
}

.apply-outline-dialog .apply-options {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.apply-outline-dialog .apply-options .info-icon {
  margin-left: 4px;
  color: #909399;
  cursor: help;
}

.apply-outline-dialog .estimated-result {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f0f9ff;
  border-radius: 6px;
  font-size: 13px;
  color: #606266;
}

/* 编辑器主体 */
.editor-main {
  flex: 1 1 auto;
  padding: 20px;
  /* 不限制高度，让内容自然撑开 */
  min-height: 400px;
}

.editor-main > template,
.editor-main > div:first-child {
  margin-top: 0;
  padding-top: 0;
}

.editor-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  /* 使用固定高度而不是flex:1，避免占据全部空间 */
  height: 200px;
  margin-top: 40px;
  color: #909399;
}

.empty-icon { font-size: 64px; margin-bottom: 16px; color: #dcdfe6; }

.editor-empty h3 { margin: 0 0 8px 0; color: #606266; }
.editor-empty p { margin: 0 0 20px 0; }

/* 标题和摘要编辑 */
.title-editor {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.title-input :deep(.el-input__inner) {
  font-size: 24px;
  font-weight: 700;
  border: none;
  padding: 0;
}

.summary-editor { margin-bottom: 20px; }

/* 块容器 */
.blocks-container { display: flex; flex-direction: column; gap: 12px; }

/* Evidence Rail 包装器 */
.content-block-wrapper {
  display: flex;
  gap: 8px;
  position: relative;
}

.content-block-wrapper.active .content-block {
  border-color: #667eea;
  background: #f5f7ff;
}

/* Evidence Rail - 段落级证据条 */
.evidence-rail {
  width: 28px;
  min-width: 28px;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 12px;
}

.evidence-indicator {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.2s;
  position: relative;
  background: #f0f2f5;
  color: #909399;
}

.evidence-indicator:hover {
  transform: scale(1.1);
}

.evidence-rail.sufficient .evidence-indicator {
  background: #e1f3d8;
  color: #67c23a;
}

.evidence-rail.needs-citation .evidence-indicator {
  background: #fdf6ec;
  color: #e6a23c;
  animation: pulse-warning 2s infinite;
}

.evidence-rail.opinion .evidence-indicator {
  background: #f0f2f5;
  color: #909399;
}

@keyframes pulse-warning {
  0%, 100% { box-shadow: 0 0 0 0 rgba(230, 162, 60, 0.4); }
  50% { box-shadow: 0 0 0 6px rgba(230, 162, 60, 0); }
}

.citation-count {
  position: absolute;
  top: -4px;
  right: -4px;
  min-width: 14px;
  height: 14px;
  background: #667eea;
  color: #fff;
  font-size: 10px;
  border-radius: 7px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 3px;
}

.content-block {
  flex: 1;
  position: relative;
  padding: 12px;
  border: 2px solid transparent;
  border-radius: 8px;
  transition: all 0.2s;
}

.content-block:hover { background: #f9fafb; }
.content-block.no-citation { border-left: 3px solid #e6a23c; }

/* 块工具栏 */
.block-toolbar {
  position: absolute;
  top: -36px;
  left: 0;
  display: flex;
  align-items: center;
  padding: 4px 8px;
  background: #fff;
  border-radius: 6px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.15);
  z-index: 10;
}

/* 块级 AI 面板 */
.block-ai-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.ai-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  color: #303133;
}

.ai-panel-context {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.ai-panel-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

/* 待应用方案卡片 */
.pending-action-card {
  margin: 12px 0;
  padding: 12px;
  background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
  border: 1px solid #7dd3fc;
  border-radius: 8px;
  animation: slideIn 0.3s ease;
}

@keyframes slideIn {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.pending-action-card .action-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  font-weight: 600;
  color: #0369a1;
}

.pending-action-card .action-diff {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.pending-action-card .diff-section {
  padding: 10px;
  border-radius: 6px;
  font-size: 13px;
  line-height: 1.5;
}

.pending-action-card .diff-section.original {
  background: #fef2f2;
  border-left: 3px solid #ef4444;
}

.pending-action-card .diff-section.modified {
  background: #f0fdf4;
  border-left: 3px solid #22c55e;
}

.pending-action-card .diff-label {
  font-size: 11px;
  font-weight: 600;
  color: #6b7280;
  margin-bottom: 4px;
  text-transform: uppercase;
}

.pending-action-card .diff-content {
  color: #374151;
  word-break: break-word;
}

.pending-action-card .action-buttons {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

/* 引用警告 */
.citation-warning {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #fdf6ec;
  border-radius: 4px;
  margin-bottom: 8px;
  font-size: 12px;
  color: #e6a23c;
}

/* 块内容样式 */
.block-content :deep(.el-input__inner),
.block-content :deep(.el-textarea__inner) {
  border: none;
  background: transparent;
  padding: 0;
}

.heading-2 :deep(.el-input__inner) { font-size: 20px; font-weight: 600; }
.heading-3 :deep(.el-input__inner) { font-size: 18px; font-weight: 600; }

.code-block :deep(.el-textarea__inner) {
  font-family: 'Consolas', 'Monaco', monospace;
  background: #f5f7fa;
  border-radius: 4px;
  padding: 12px;
}

.quote-block :deep(.el-textarea__inner) {
  border-left: 3px solid #667eea;
  padding-left: 12px;
  font-style: italic;
}

/* 数据块样式 */
.data-block {
  background: #f8fafc;
  border-radius: 8px;
  padding: 12px;
}

.data-block-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  gap: 12px;
}

.data-input :deep(.el-textarea__inner) {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 12px;
  line-height: 1.5;
}

.data-preview {
  margin-top: 12px;
  border-radius: 6px;
  overflow: hidden;
}

.data-preview :deep(.el-table) {
  font-size: 12px;
}

/* 图表块样式 */
.chart-block {
  background: #f8fafc;
  border-radius: 8px;
  padding: 12px;
}

.chart-block-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.chart-container {
  width: 100%;
  height: 300px;
  background: #fff;
  border-radius: 6px;
  border: 1px solid #e4e7ed;
}

.chart-description {
  margin-top: 12px;
}

.chart-description :deep(.el-textarea__inner) {
  font-size: 13px;
  color: #606266;
}

/* 块脚注 */
.block-citations {
  margin-top: 8px;
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.citation-ref {
  padding: 2px 6px;
  background: #667eea;
  color: #fff;
  border-radius: 4px;
  font-size: 11px;
  cursor: pointer;
  transition: all 0.2s;
}

.citation-ref:hover { background: #5a6fd6; transform: scale(1.05); }

/* Citation Card 悬浮卡片 */
.citation-card {
  padding: 4px;
}

.citation-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.citation-number {
  font-weight: 600;
  color: #667eea;
}

.citation-card-title {
  font-weight: 600;
  font-size: 13px;
  color: #303133;
  line-height: 1.4;
  margin-bottom: 6px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.citation-card-authors {
  font-size: 12px;
  color: #606266;
  margin-bottom: 4px;
}

.citation-card-year {
  font-size: 11px;
  color: #909399;
  margin-bottom: 8px;
}

.citation-card-snippet {
  font-size: 12px;
  color: #606266;
  line-height: 1.5;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
  margin-bottom: 8px;
}

.citation-card-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  border-top: 1px solid #e4e7ed;
  padding-top: 8px;
}

/* 添加块栏 */
.add-block-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 0;
}

.ai-command-input {
  flex: 1;
  max-width: 400px;
}

.ai-prefix {
  color: #667eea;
  font-weight: 600;
}

/* 预览容器 */
.preview-container {
  padding: 20px;
  background: #fff;
}

.markdown-preview {
  line-height: 1.8;
}

.markdown-preview :deep(h1) { font-size: 28px; margin: 24px 0 16px; }
.markdown-preview :deep(h2) { font-size: 22px; margin: 20px 0 12px; }
.markdown-preview :deep(h3) { font-size: 18px; margin: 16px 0 10px; }
.markdown-preview :deep(p) { margin: 12px 0; }
.markdown-preview :deep(pre) {
  background: #f5f7fa;
  padding: 16px;
  border-radius: 6px;
  overflow-x: auto;
}
.markdown-preview :deep(blockquote) {
  border-left: 4px solid #667eea;
  padding-left: 16px;
  margin: 16px 0;
  color: #606266;
}

/* 文末 References 参考文献区 */
.references-section {
  margin-top: 32px;
  padding: 20px;
  background: linear-gradient(135deg, #f8f9ff 0%, #f0f4ff 100%);
  border-radius: 12px;
  border: 1px solid #e4e7ed;
}

.references-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 2px solid #667eea;
}

.references-header h3 {
  margin: 0;
  font-size: 16px;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.references-header h3 .el-icon {
  color: #667eea;
}

.references-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.references-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.reference-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px 16px;
  background: #fff;
  border-radius: 8px;
  border-left: 3px solid #667eea;
  transition: all 0.2s;
}

.reference-item:hover {
  background: #f5f7ff;
  transform: translateX(4px);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.15);
}

.ref-number {
  font-weight: 700;
  color: #667eea;
  min-width: 32px;
  font-size: 14px;
}

.ref-content {
  flex: 1;
  font-size: 13px;
  line-height: 1.6;
  color: #606266;
  word-break: break-word;
}

.ref-actions {
  display: flex;
  gap: 4px;
  opacity: 0;
  transition: opacity 0.2s;
}

.reference-item:hover .ref-actions {
  opacity: 1;
}

/* 右侧Agent面板 */
.agent-panel {
  width: 320px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  position: sticky;
  top: 20px;
  /* 移除高度限制，让内容自然撑开 */
  max-height: none;
  overflow: visible;
  transition: width 0.3s;
  align-self: flex-start;
}

.agent-panel.collapsed { width: 40px; }

.agent-panel .panel-toggle {
  left: -12px;
  right: auto;
  border-radius: 12px 0 0 12px;
  box-shadow: -2px 0 8px rgba(0, 0, 0, 0.1);
}

.agent-panel .panel-content {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.agent-panel :deep(.el-tabs) {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.agent-panel :deep(.el-tabs__content) {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

/* AI助手区域 */
.assistant-section { display: flex; flex-direction: column; gap: 16px; }

.quick-actions h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.action-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.action-grid .el-button { justify-content: flex-start; }

/* AI对话 */
.ai-chat { flex: 1; display: flex; flex-direction: column; }
.ai-chat h4 { margin: 0 0 12px 0; font-size: 14px; }

.chat-messages {
  flex: 1;
  max-height: 200px;
  overflow-y: auto;
  padding: 8px;
  background: #f9fafb;
  border-radius: 6px;
  margin-bottom: 12px;
}

.chat-msg {
  padding: 8px 12px;
  margin-bottom: 8px;
  border-radius: 8px;
  font-size: 13px;
}

.chat-msg.user {
  background: #667eea;
  color: #fff;
  margin-left: 20px;
}

.chat-msg.assistant {
  background: #fff;
  border: 1px solid #e4e7ed;
  margin-right: 20px;
}

/* AI对话选项 */
.ai-chat-options {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  padding: 8px 12px;
  background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
  border-radius: 8px;
  border: 1px solid #bae6fd;
}

.ai-chat-options .el-checkbox {
  margin-right: 0;
}

.ai-chat-options .help-icon {
  color: #94a3b8;
  cursor: help;
  font-size: 14px;
}

/* 消息中的内容块操作区域 */
.msg-blocks-actions {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed #e4e7ed;
}

.blocks-preview {
  margin-bottom: 8px;
}

.blocks-preview .el-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.blocks-buttons {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.blocks-buttons .el-button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

/* 质量面板 */
.quality-section h4 {
  margin: 0 0 16px 0;
  font-size: 14px;
}

.quality-chart {
  height: 180px;
  margin-bottom: 16px;
}

.quality-metrics { display: flex; flex-direction: column; gap: 12px; }

.metric-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.metric-label {
  font-size: 12px;
  color: #606266;
}

/* 引用质量分析区域 */
.citation-quality-section {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #e4e7ed;
}

.citation-quality-section h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
  color: #667eea;
}

/* 引用覆盖率仪表盘 */
.coverage-dashboard {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 16px;
  background: linear-gradient(135deg, #f8f9ff 0%, #f0f4ff 100%);
  border-radius: 12px;
  margin-bottom: 16px;
}

.coverage-gauge {
  flex-shrink: 0;
}

.coverage-gauge .coverage-value {
  display: block;
  font-size: 20px;
  font-weight: 700;
  color: #303133;
}

.coverage-gauge .coverage-label {
  display: block;
  font-size: 11px;
  color: #909399;
  margin-top: 2px;
}

.coverage-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.coverage-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #606266;
}

.coverage-icon {
  font-size: 14px;
}

.coverage-icon.sufficient {
  color: #67c23a;
}

.coverage-icon.warning {
  color: #e6a23c;
}

.coverage-icon.opinion {
  color: #909399;
}

.citation-stats {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-bottom: 16px;
}

.stat-card {
  padding: 12px;
  background: linear-gradient(135deg, #f5f7ff 0%, #e8ecff 100%);
  border-radius: 8px;
  text-align: center;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #667eea;
}

.stat-label {
  font-size: 11px;
  color: #909399;
  margin-top: 4px;
}

.source-distribution,
.year-distribution {
  margin-bottom: 12px;
}

.distribution-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 12px;
  color: #606266;
}

.distribution-bars {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.distribution-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.source-name {
  font-size: 11px;
  color: #909399;
  min-width: 80px;
}

.distribution-item .el-progress {
  flex: 1;
}

.source-count {
  font-size: 11px;
  color: #606266;
  min-width: 20px;
  text-align: right;
}

.year-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

/* 改进建议 */
.suggestions { margin-top: 16px; }
.suggestions h4 { margin: 0 0 12px 0; font-size: 14px; }

.suggestion-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 8px;
  background: #f9fafb;
  border-radius: 6px;
  margin-bottom: 8px;
  font-size: 12px;
}

.suggestion-item .warning { color: #e6a23c; }
.suggestion-item .info { color: #409eff; }

/* 时间线 */
.timeline-section h4 {
  margin: 0 0 16px 0;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.timeline-step { padding: 4px 0; }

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
}

.step-result {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: #67c23a;
  margin-top: 4px;
}

/* 版本历史 */
.versions-section h4 {
  margin: 0;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.versions-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.version-stats {
  display: flex;
  gap: 12px;
  padding: 12px;
  background: linear-gradient(135deg, #f5f7ff 0%, #e8ecff 100%);
  border-radius: 8px;
  margin-bottom: 16px;
}

.version-stats .stat-item {
  flex: 1;
  text-align: center;
  padding: 8px;
}

.version-stats .stat-value {
  font-size: 18px;
  font-weight: 700;
  color: #667eea;
}

.version-stats .stat-label {
  font-size: 10px;
  color: #909399;
  margin-top: 2px;
}

.version-list { display: flex; flex-direction: column; gap: 8px; max-height: 400px; overflow-y: auto; }

.version-item {
  padding: 10px;
  background: #f9fafb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border-left: 3px solid transparent;
}

.version-item:hover {
  background: #f0f2f5;
  transform: translateX(4px);
}

.version-item.snapshot {
  background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
  border-left-color: #f59e0b;
}

.version-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.version-info {
  display: flex;
  align-items: center;
  gap: 6px;
}

.snapshot-icon {
  color: #f59e0b;
  font-size: 14px;
}

.version-time {
  font-size: 12px;
  color: #303133;
  font-weight: 500;
}

.version-date {
  font-size: 11px;
  color: #909399;
}

.version-summary {
  font-size: 12px;
  color: #606266;
  margin-bottom: 8px;
}

.version-summary .word-count {
  color: #909399;
}

.version-actions {
  display: flex;
  gap: 4px;
  opacity: 0;
  transition: opacity 0.2s;
}

.version-item:hover .version-actions {
  opacity: 1;
}

/* Brief表单 */
.brief-form :deep(.el-form-item) { margin-bottom: 16px; }

/* 语气选择器 */
.tone-selector {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

/* 版本对比对话框 */
.diff-container {
  display: flex;
  gap: 16px;
}

.diff-panel {
  flex: 1;
  max-height: 400px;
  overflow-y: auto;
}

.diff-panel h4 { margin: 0 0 12px 0; }

.diff-content {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 6px;
  font-size: 12px;
  white-space: pre-wrap;
}

.diff-panel.old .diff-content { border-left: 3px solid #f56c6c; }
.diff-panel.new .diff-content { border-left: 3px solid #67c23a; }

/* 引用详情对话框 */
.citation-detail .detail-item {
  margin-bottom: 12px;
}

.citation-detail .label {
  font-weight: 600;
  color: #606266;
  margin-right: 8px;
}

.citation-detail .snippet {
  margin-top: 8px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 6px;
  font-size: 13px;
  line-height: 1.6;
}

/* 导出对话框样式 */
.export-dialog {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.export-dialog .el-form-item {
  margin-bottom: 16px;
}

.export-preview {
  background: #f9fafb;
  border-radius: 8px;
  padding: 16px;
}

.export-preview h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.export-preview .preview-info {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.export-preview .info-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.export-preview .info-item .label {
  color: #909399;
  min-width: 60px;
}

.export-preview .info-item .value {
  color: #303133;
  font-weight: 500;
}

/* 论文模式搜索栏 */
.paper-search-bar {
  margin-top: 12px;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 6px;
}

.paper-search-bar .search-count {
  font-size: 12px;
  color: #909399;
  margin-right: 8px;
}

/* 浮动目录面板 */
.floating-toc-panel {
  position: absolute;
  left: 16px;
  top: 60px;
  width: 260px;
  max-height: 400px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
  z-index: 100;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.toc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid #e4e7ed;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.toc-header h4 {
  margin: 0;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.toc-header .el-button {
  color: #fff;
}

.toc-content {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
}

.toc-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 13px;
}

.toc-item:hover {
  background: #f5f7fa;
}

.toc-item.active {
  background: #ecf5ff;
  border-left: 3px solid #667eea;
}

.toc-item.level-2 { padding-left: 16px; }
.toc-item.level-3 { padding-left: 32px; font-size: 12px; }
.toc-item.level-4 { padding-left: 48px; font-size: 12px; color: #909399; }

.toc-number {
  color: #667eea;
  font-weight: 600;
  min-width: 30px;
}

.toc-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 浮动问题面板 */
.floating-issues-panel {
  position: absolute;
  right: 16px;
  top: 60px;
  width: 320px;
  max-height: 500px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
  z-index: 100;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.issues-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid #e4e7ed;
  background: linear-gradient(135deg, #f56c6c 0%, #e6a23c 100%);
  color: #fff;
}

.issues-header h4 {
  margin: 0;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.issues-header .el-button {
  color: #fff;
}

.issues-content {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.issues-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.issue-item {
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
  border-left: 3px solid #909399;
  cursor: pointer;
  transition: all 0.2s;
}

.issue-item:hover {
  background: #f0f2f5;
  transform: translateX(4px);
}

.issue-item.error { border-left-color: #f56c6c; }
.issue-item.warning { border-left-color: #e6a23c; }
.issue-item.info { border-left-color: #409eff; }
.issue-item.suggestion { border-left-color: #67c23a; }

.issue-header {
  display: flex;
  gap: 6px;
  margin-bottom: 8px;
}

.issue-message {
  font-size: 13px;
  color: #303133;
  line-height: 1.5;
  margin-bottom: 8px;
}

.issue-location {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: #909399;
  margin-bottom: 6px;
}

.issue-suggestion {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  font-size: 12px;
  color: #67c23a;
  background: #f0f9eb;
  padding: 8px;
  border-radius: 4px;
  margin-bottom: 8px;
}

.issue-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

/* 响应式设计 */
@media (max-width: 1400px) {
  .sources-panel { width: 260px; }
  .agent-panel { width: 280px; }
}

@media (max-width: 1200px) {
  .studio-content { flex-direction: column; }
  .sources-panel, .agent-panel {
    width: 100%;
    max-height: 300px;
  }
  .sources-panel.collapsed, .agent-panel.collapsed {
    max-height: 40px;
  }
}

@media (max-width: 768px) {
  .blog-studio { padding: 12px; }
  .header-main { flex-direction: column; gap: 12px; text-align: center; }
  .brief-card { flex-wrap: wrap; justify-content: center; }
}

/* AI审稿对话框样式 */
.review-dialog {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.journal-selection h4 {
  margin: 0 0 12px 0;
  font-size: 15px;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.journal-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.journal-name {
  font-weight: 500;
}

.custom-criteria {
  margin-top: 12px;
}

/* 审稿结果样式 */
.review-result {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.overall-assessment {
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 20px;
  background: linear-gradient(135deg, #f5f7ff 0%, #e8ecff 100%);
  border-radius: 12px;
}

.assessment-header {
  flex: 1;
}

.assessment-header h4 {
  margin: 0 0 12px 0;
  font-size: 16px;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.overall-score {
  flex-shrink: 0;
}

.overall-score .score-value {
  display: block;
  font-size: 28px;
  font-weight: 700;
  color: #303133;
}

.overall-score .score-label {
  display: block;
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.confidence-level {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #606266;
  margin-top: 12px;
}

/* 分项评分 */
.dimension-scores h4 {
  margin: 0 0 16px 0;
  font-size: 15px;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.score-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.score-item {
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
}

.dimension-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.dimension-name {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
}

.dimension-score {
  font-size: 14px;
  font-weight: 700;
  color: #667eea;
}

.dimension-comment {
  font-size: 12px;
  color: #606266;
  margin-top: 8px;
  line-height: 1.5;
}

/* 详细意见折叠面板 */
.detailed-comments {
  margin-top: 8px;
}

.collapse-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
}

.collapse-title .strength-icon { color: #67c23a; }
.collapse-title .weakness-icon { color: #f56c6c; }
.collapse-title .suggestion-icon { color: #e6a23c; }
.collapse-title .fit-icon { color: #409eff; }

.comment-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.comment-list li {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px;
  margin-bottom: 8px;
  background: #f9fafb;
  border-radius: 8px;
}

.comment-list li > span {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.comment-list.strengths li {
  border-left: 3px solid #67c23a;
}

.comment-list.weaknesses li {
  border-left: 3px solid #f56c6c;
}

.comment-list li .suggestion {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 8px;
  background: #f0f9eb;
  border-radius: 4px;
  font-size: 12px;
  color: #67c23a;
}

.comment-list li .location {
  margin-top: 4px;
}

/* 建议列表 */
.suggestions-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.suggestion-card {
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
  border-left: 3px solid #e6a23c;
}

.suggestion-card .suggestion-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.suggestion-card .suggestion-category {
  font-size: 12px;
  color: #909399;
}

.suggestion-card .suggestion-content {
  font-size: 13px;
  color: #303133;
  line-height: 1.6;
}

.suggestion-card .suggestion-example {
  margin-top: 8px;
  padding: 8px;
  background: #f0f2f5;
  border-radius: 4px;
  font-size: 12px;
  color: #606266;
}

/* 期刊匹配度 */
.journal-fit {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.fit-score {
  display: flex;
  align-items: center;
  gap: 12px;
}

.fit-score span {
  font-size: 13px;
  color: #606266;
  min-width: 60px;
}

.fit-score .el-progress {
  flex: 1;
}

.fit-analysis {
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  padding: 12px;
  background: #f9fafb;
  border-radius: 6px;
}

.alternative-journals {
  font-size: 13px;
  color: #606266;
}

/* 审稿操作按钮 */
.review-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid #e4e7ed;
}

/* 审稿占位提示 */
.review-placeholder {
  text-align: center;
  padding: 20px;
}

.review-tips {
  margin-top: 24px;
  text-align: left;
}

.review-tips h5 {
  margin: 0 0 16px 0;
  font-size: 14px;
  color: #303133;
  text-align: center;
}

.tips-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.tip-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  font-size: 13px;
  color: #606266;
}

.tip-item .el-icon {
  color: #667eea;
  font-size: 16px;
}

/* 滚动条样式 */
.sources-panel ::-webkit-scrollbar,
.editor-main ::-webkit-scrollbar,
.agent-panel ::-webkit-scrollbar {
  width: 6px;
}

.sources-panel ::-webkit-scrollbar-thumb,
.editor-main ::-webkit-scrollbar-thumb,
.agent-panel ::-webkit-scrollbar-thumb {
  background: #dcdfe6;
  border-radius: 3px;
}

.sources-panel ::-webkit-scrollbar-thumb:hover,
.editor-main ::-webkit-scrollbar-thumb:hover,
.agent-panel ::-webkit-scrollbar-thumb:hover {
  background: #c0c4cc;
}
</style>