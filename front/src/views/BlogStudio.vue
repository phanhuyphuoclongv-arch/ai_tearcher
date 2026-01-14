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
        <div class="outline-bar">
          <div class="outline-header">
            <el-button size="small" @click="showOutlineView = !showOutlineView" :type="showOutlineView ? 'primary' : ''">
              <el-icon><List /></el-icon> 大纲
            </el-button>
            <el-button size="small" @click="generateOutline" :loading="generatingOutline" :disabled="!currentBlog">
              <el-icon><MagicStick /></el-icon> AI生成大纲
            </el-button>
            <el-button size="small" @click="togglePreviewMode" :type="previewMode ? 'success' : ''">
              <el-icon><View /></el-icon> {{ previewMode ? '编辑' : '预览' }}
            </el-button>
          </div>

          <!-- 大纲树 -->
          <div v-show="showOutlineView" class="outline-tree">
            <el-tree
              :data="outlineData"
              :props="{ label: 'title', children: 'children' }"
              draggable
              default-expand-all
              @node-drop="handleOutlineDrop"
            >
              <template #default="{ node, data }">
                <div class="outline-node">
                  <span class="node-title">{{ data.title }}</span>
                  <div class="node-stats">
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
                      <el-button @click="aiBlockAction('expand', idx)" :loading="blockLoading === idx">
                        <el-icon><FullScreen /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip content="缩写">
                      <el-button @click="aiBlockAction('condense', idx)" :loading="blockLoading === idx">
                        <el-icon><Minus /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip content="改写">
                      <el-button @click="aiBlockAction('rewrite', idx)" :loading="blockLoading === idx">
                        <el-icon><RefreshRight /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip content="换语气">
                      <el-button @click="showToneSelector(idx)">
                        <el-icon><ChatDotRound /></el-icon>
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
                  <el-button size="small" type="danger" text @click="deleteBlock(idx)">
                    <el-icon><Delete /></el-icon>
                  </el-button>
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
                  <div class="chat-messages">
                    <div v-for="(msg, idx) in aiMessages" :key="idx" :class="['chat-msg', msg.role]">
                      <div class="msg-content">{{ msg.content }}</div>
                    </div>
                  </div>
                  <div class="chat-input">
                    <el-input v-model="aiChatInput" placeholder="问AI任何问题..." @keyup.enter="sendAiChat">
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
                <h4>版本历史</h4>
                <el-empty v-if="versionHistory.length === 0" description="暂无版本记录" :image-size="60" />
                <div v-else class="version-list">
                  <div v-for="(ver, idx) in versionHistory" :key="idx" class="version-item" @click="previewVersion(ver)">
                    <div class="version-header">
                      <span class="version-time">{{ ver.time }}</span>
                      <el-tag size="small">{{ ver.action }}</el-tag>
                    </div>
                    <div class="version-summary">{{ ver.summary }}</div>
                    <div class="version-actions">
                      <el-button size="small" text @click.stop="diffVersion(ver)">
                        <el-icon><View /></el-icon> 对比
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
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Edit, Plus, Search, Loading, Document, Clock, Calendar, Share,
  Promotion, CircleCheck, CircleClose, Warning, Download, CopyDocument,
  Setting, Delete, ChatDotRound, MagicStick, Check, Connection,
  DArrowLeft, DArrowRight, List, View, Lock, FullScreen, Minus,
  RefreshRight, Postcard, Tickets, Monitor, ChatLineSquare, Collection,
  TrendCharts, InfoFilled, RefreshLeft, Lightning, Reading, DataLine, FolderAdd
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
const showOutlineView = ref(false)
const generatingOutline = ref(false)
const outlineData = ref([])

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
const aiChatInput = ref('')
const aiChatLoading = ref(false)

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
  // 初始化
})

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
    showOutlineView.value = true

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

  contentBlocks.value.push(newBlock)
  activeBlockIndex.value = contentBlocks.value.length - 1

  if (type === 'ai') {
    // 触发 AI 生成
    aiBlockAction('generate', contentBlocks.value.length - 1)
  }

  saveVersion('添加块')
}

const deleteBlock = (idx) => {
  contentBlocks.value.splice(idx, 1)
  if (activeBlockIndex.value >= contentBlocks.value.length) {
    activeBlockIndex.value = contentBlocks.value.length - 1
  }
  saveVersion('删除块')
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
    example: '添加例子', generate: '生成段落'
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
      showOutlineView.value = true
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
    const response = await axios.post(`${API_BASE}/blog/ai-chat`, {
      message: userMessage,
      context: getFullContent().slice(0, 3000),
      brief: currentBlog.value?.brief
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    aiMessages.value.push({ role: 'assistant', content: response.data.reply })
  } catch (error) {
    aiMessages.value.push({ role: 'assistant', content: '抱歉，处理请求时出错了。' })
  } finally {
    aiChatLoading.value = false
  }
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
    action,
    summary: `${contentBlocks.value.length} 个块, ${citedSources.value.length} 个引用`,
    content: JSON.stringify({ blocks: contentBlocks.value, title: currentBlog.value?.title, summary: currentBlog.value?.summary })
  })
  // 只保留最近20个版本
  if (versionHistory.value.length > 20) {
    versionHistory.value = versionHistory.value.slice(0, 20)
  }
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
}

/* 顶部标题区 */
.studio-header {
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
  min-height: 0;
}

/* 左侧来源面板 */
.sources-panel {
  width: 300px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  position: relative;
  transition: width 0.3s;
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
  overflow: hidden;
}

.outline-bar {
  padding: 12px 16px;
  border-bottom: 1px solid #e4e7ed;
}

.outline-header {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.outline-tree {
  max-height: 200px;
  overflow-y: auto;
  padding: 8px;
  background: #f9fafb;
  border-radius: 6px;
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

.lock-icon { color: #909399; font-size: 12px; }

/* 编辑器主体 */
.editor-main {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.editor-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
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
  position: relative;
  transition: width 0.3s;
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
.versions-section h4 { margin: 0 0 16px 0; font-size: 14px; }

.version-list { display: flex; flex-direction: column; gap: 8px; }

.version-item {
  padding: 10px;
  background: #f9fafb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.version-item:hover {
  background: #f0f2f5;
  transform: translateX(4px);
}

.version-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.version-time {
  font-size: 12px;
  color: #909399;
}

.version-summary {
  font-size: 12px;
  color: #606266;
  margin-bottom: 8px;
}

.version-actions {
  display: flex;
  gap: 8px;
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