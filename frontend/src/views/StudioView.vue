<template>
  <div v-if="pipeline" class="studio-view">
    <div class="studio-topline">
      <RouterLink to="/app/pipelines" class="back-link"><ArrowLeft :size="15" /> 返回流水线库</RouterLink>
      <span class="studio-breadcrumb">工作室 / {{ isNew ? '新建流水线' : `#${pipeline.id}` }}</span>
    </div>

    <header class="studio-header">
      <div class="studio-title-block">
        <div class="studio-title-meta">
          <StatusPill :status="isRunning ? 'running' : pipeline.status" :label="isRunning ? '正在运行' : ''" />
          <span class="studio-updated">{{ dirty ? '有未保存修改' : (isNew ? '尚未保存' : `上次保存 ${timeAgo(pipeline.updated_at)}`) }}</span>
        </div>
        <div class="studio-name-row">
          <input v-model="pipeline.name" class="studio-name-input" aria-label="流水线名称" maxlength="80" @input="dirty = true" />
          <span class="studio-shortcut">Ctrl S 保存</span>
        </div>
      </div>
      <div class="studio-actions">
        <button class="btn btn-white btn-sm" type="button" :disabled="saving || (!dirty && !isNew)" @click="save()"><LoaderCircle v-if="saving" :size="14" class="spin" /><Save v-else :size="15" /> {{ saving ? '保存中…' : '保存' }}</button>
        <button class="btn btn-soft btn-sm" type="button" :disabled="saving" @click="publish()"><Rocket :size="14" /> {{ pipeline.status === 'online' ? '已上线' : '发布上线' }}</button>
        <button class="btn btn-cobalt btn-sm studio-run-btn" type="button" :disabled="isRunning || saving" @click="run()"><LoaderCircle v-if="isRunning" :size="14" class="spin" /><Play v-else :size="13" fill="currentColor" /> {{ isRunning ? '运行中…' : '立即运行' }}</button>
      </div>
    </header>

    <div class="studio-layout">
      <section class="canvas-panel panel">
        <header class="canvas-head">
          <div class="canvas-title">
            <span class="canvas-icon"><Workflow :size="17" /></span>
            <div><h2>编排画布</h2><p>{{ pipeline.steps.length }} 个节点 · {{ pipeline.quality_rules.length }} 条质量规则 · {{ modeLabel(pipeline.mode) }}模式</p></div>
          </div>
          <div class="canvas-tools">
            <div class="segmented" role="group" aria-label="画布显示方式">
              <button type="button" :class="{ active: canvasMode === 'canvas' }" @click="canvasMode = 'canvas'"><Network :size="13" /> 画布</button>
              <button type="button" :class="{ active: canvasMode === 'list' }" @click="canvasMode = 'list'"><ListTree :size="13" /> 列表</button>
            </div>
            <div class="add-node-wrap">
              <button class="btn btn-soft btn-sm" type="button" @click="addMenuOpen = !addMenuOpen"><Plus :size="14" /> 添加节点 <ChevronDown :size="13" /></button>
              <div v-if="addMenuOpen" class="add-node-menu">
                <button v-for="item in addableNodes" :key="item.type" type="button" @click="addNode(item.type)"><span :class="`type-${item.type}`"><component :is="stepIcon(item.type)" :size="15" /></span><div><strong>{{ item.label }}</strong><small>{{ item.hint }}</small></div></button>
              </div>
              <button v-if="addMenuOpen" class="menu-dismiss" type="button" aria-label="关闭节点菜单" @click="addMenuOpen = false"></button>
            </div>
          </div>
        </header>

        <div class="canvas-workspace">
          <template v-if="canvasMode === 'canvas'">
            <div class="studio-canvas">
              <div class="canvas-grid" aria-hidden="true"></div>
              <div class="canvas-meta-tag tag-source"><i></i> SOURCE</div>
              <div class="canvas-meta-tag tag-sink"><i></i> SINK</div>
              <div class="canvas-scroll">
                <div class="canvas-inner" :style="{ width: `${canvasWidth}px`, height: `${canvasHeight}px` }">
                  <svg class="canvas-links" :width="canvasWidth" :height="canvasHeight" aria-hidden="true">
                    <defs><marker :id="arrowId" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" /></marker></defs>
                    <path v-for="edge in edges" :key="edge.id" :d="edge.d" :class="['canvas-edge', edge.state]" :marker-end="`url(#${arrowId})`" />
                  </svg>
                  <button v-for="(step, index) in pipeline.steps" :key="step.id" type="button" class="canvas-node" :class="[`type-${step.type}`, nodeState(index), { selected: activeStepId === step.id }]" :style="{ left: `${nodePosition(index).x}px`, top: `${nodePosition(index).y}px`, width: `${NODE_W}px` }" :aria-pressed="activeStepId === step.id" @click="selectStep(step.id)">
                    <span class="node-icon"><component :is="stepIcon(step.type)" :size="18" /></span>
                    <span class="node-copy"><small>{{ typeLabel(step.type) }}</small><strong>{{ step.name }}</strong><em>{{ step.subtitle || '点击配置节点' }}</em></span>
                    <span class="node-number">{{ String(index + 1).padStart(2, '0') }}</span>
                    <span v-if="nodeState(index) === 'running'" class="node-running-ring"></span>
                    <Check v-if="nodeState(index) === 'done'" :size="14" class="node-done-check" />
                  </button>
                  <div v-if="pipeline.steps.length <= 6" class="canvas-agent-tip">
                    <span><Sparkles :size="14" /></span>
                    <div><small>AGENT 建议</small><p>在聚合前增加状态过滤，可减少约 18% 的扫描行数。</p></div>
                  </div>
                </div>
              </div>
              <div class="canvas-legend"><span><i class="legend-io"></i> 数据源 / 目标</span><span><i class="legend-agent"></i> Agent / 质量</span><span><i class="legend-transform"></i> 数据转换</span><span class="legend-hint">点击节点在右侧编辑配置</span></div>
            </div>

            <div v-if="state.runProgress?.pipelineId === pipeline.id && state.runProgress?.status === 'running'" class="run-banner">
              <span class="run-banner-orb"><LoaderCircle :size="16" class="spin" /></span>
              <div><strong>流水线正在运行</strong><p>正在执行第 {{ Math.min((state.runProgress.activeStepIndex || 0) + 1, pipeline.steps.length) }} / {{ pipeline.steps.length }} 个节点 · {{ state.runProgress.logs?.at(-1)?.message || '正在初始化执行引擎…' }}</p></div>
              <div class="run-banner-progress"><i :style="{ width: `${Math.min(((state.runProgress.activeStepIndex || 0) / Math.max(pipeline.steps.length, 1)) * 100 + 8, 100)}%` }"></i></div>
            </div>
          </template>

          <div v-else class="studio-list-view">
            <div v-for="(step, index) in pipeline.steps" :key="step.id" class="studio-list-row" :class="[{ selected: activeStepId === step.id }, nodeState(index)]" @click="selectStep(step.id)">
              <span class="list-index">{{ String(index + 1).padStart(2, '0') }}</span>
              <span class="list-icon" :class="`type-${step.type}`"><component :is="stepIcon(step.type)" :size="17" /></span>
              <div><strong>{{ step.name }}</strong><p>{{ step.subtitle }}</p></div>
              <span class="list-type">{{ typeLabel(step.type) }}</span>
              <StatusPill v-if="nodeState(index) === 'done'" status="success" label="已完成" /><StatusPill v-else-if="nodeState(index) === 'running'" status="running" label="执行中" /><span v-else class="list-idle">待配置</span>
              <ChevronRight :size="16" />
            </div>
          </div>
        </div>

        <section class="run-console" :class="{ expanded: consoleExpanded }">
          <header class="console-head">
            <div class="console-tabs" role="tablist" aria-label="运行结果">
              <button type="button" role="tab" :aria-selected="runTab === 'logs'" :class="{ active: runTab === 'logs' }" @click="runTab = 'logs'"><TerminalSquare :size="14" /> 运行日志 <span v-if="currentLogs.length">{{ currentLogs.length }}</span></button>
              <button type="button" role="tab" :aria-selected="runTab === 'preview'" :class="{ active: runTab === 'preview' }" @click="runTab = 'preview'"><Table2 :size="14" /> 数据预览</button>
              <button type="button" role="tab" :aria-selected="runTab === 'quality'" :class="{ active: runTab === 'quality' }" @click="runTab = 'quality'"><ShieldCheck :size="14" /> 质量报告</button>
            </div>
            <div class="console-status">
              <span v-if="isRunning" class="console-live"><i></i> RUNNING #{{ state.runProgress.runId }}</span>
              <span v-else-if="latestRun" class="console-last">最近运行 {{ timeAgo(latestRun.started_at) }} · {{ formatDuration(latestRun.duration_ms) }}</span>
              <button class="console-toggle" type="button" :aria-label="consoleExpanded ? '收起运行控制台' : '展开运行控制台'" @click="consoleExpanded = !consoleExpanded"><ChevronUp :size="16" :class="{ rotated: !consoleExpanded }" /></button>
            </div>
          </header>

          <div v-show="consoleExpanded" class="console-body">
            <div v-if="runTab === 'logs'" ref="consoleBody" class="console-logs" role="log" aria-live="polite">
              <div v-if="!currentLogs.length && !isRunning" class="console-empty"><TerminalSquare :size="23" /><div><strong>还没有运行日志</strong><p>点击右上角“立即运行”，这里会实时显示每个节点的执行情况。</p></div></div>
              <div v-if="isRunning && !currentLogs.length" class="console-line pending"><span class="log-time">--:--:--</span><span class="log-step">执行引擎</span><span class="log-message">正在准备运行环境，连接数据源…</span></div>
              <div v-for="(log, index) in currentLogs" :key="`${log.time}-${index}`" class="console-line" :class="log.level">
                <span class="log-time">{{ formatTime(log.time) }}</span><span class="log-level">{{ log.level === 'error' ? 'ERR' : 'OK ' }}</span><span class="log-step">{{ log.step }}</span><span class="log-message">{{ log.message }}</span><span class="log-duration">{{ log.duration_ms }}ms</span>
              </div>
              <div v-if="isRunning" class="console-cursor"><i></i><span>正在执行…</span></div>
            </div>

            <div v-else-if="runTab === 'preview'" class="console-preview">
              <div class="preview-caption"><span>输出样例 · 展示前 6 行</span><span>{{ previewRows.length }} 行样例 · {{ previewColumns.length }} 个字段</span></div>
              <div class="console-table-wrap"><table class="console-table"><thead><tr><th v-for="column in previewColumns" :key="column.name">{{ column.name }}<small>{{ column.type }}</small></th></tr></thead><tbody><tr v-for="(row, index) in previewRows.slice(0, 6)" :key="index"><td v-for="column in previewColumns" :key="column.name">{{ formatCell(row[column.name]) }}</td></tr></tbody></table></div>
            </div>

            <div v-else class="console-quality">
              <div class="quality-score-block"><span class="quality-score-label">最近一次质量得分</span><strong>{{ latestRun?.quality_score ?? estimatedQuality }}<small>/100</small></strong><StatusPill :status="(latestRun?.quality_score ?? estimatedQuality) >= 95 ? 'success' : 'warning'" :label="(latestRun?.quality_score ?? estimatedQuality) >= 95 ? '质量达标' : '需要关注'" /></div>
              <div class="quality-metrics"><div><span>读取行数</span><strong>{{ formatNumber(latestRun?.rows_read || estimatedRows) }}</strong></div><div><span>写入行数</span><strong>{{ formatNumber(latestRun?.rows_written || estimatedRows) }}</strong></div><div><span>拦截行数</span><strong>{{ formatNumber(latestRun?.rows_rejected || 0) }}</strong></div><div><span>运行耗时</span><strong>{{ formatDuration(latestRun?.duration_ms || 0) }}</strong></div></div>
              <div class="quality-rules-report"><h4>质量规则</h4><div v-for="(rule, index) in pipeline.quality_rules" :key="index" class="rule-report-row"><span :class="`rule-level-${rule.level || 'warn'}`">{{ (rule.level || 'warn') === 'error' ? '拦截' : '告警' }}</span><code>{{ rule.field }}</code><p>{{ ruleLabel(rule) }}</p><CheckCircle2 :size="15" /></div><p v-if="!pipeline.quality_rules.length" class="no-rules">还没有质量规则，添加一个质量门节点后在这里配置。</p></div>
            </div>
          </div>
        </section>
      </section>

      <aside class="inspector-panel panel">
        <div class="inspector-tabs" role="tablist" aria-label="配置面板">
          <button type="button" :class="{ active: inspectorTab === 'node' }" @click="inspectorTab = 'node'"><SlidersHorizontal :size="14" /> 节点配置</button>
          <button type="button" :class="{ active: inspectorTab === 'settings' }" @click="inspectorTab = 'settings'"><Settings2 :size="14" /> 流水线设置</button>
        </div>

        <template v-if="inspectorTab === 'node' && selectedStep">
          <div class="inspector-head">
            <span class="inspector-node-icon" :class="`type-${selectedStep.type}`"><component :is="stepIcon(selectedStep.type)" :size="19" /></span>
            <div><small>{{ typeLabel(selectedStep.type) }}节点</small><h2>{{ selectedStep.name }}</h2></div>
            <span class="inspector-step-no">{{ String(selectedStepIndex + 1).padStart(2, '0') }}</span>
          </div>
          <div class="inspector-body">
            <div class="field"><label class="field-label" for="step-name">节点名称</label><input id="step-name" v-model="selectedStep.name" class="input" maxlength="80" /></div>
            <div class="field"><label class="field-label" for="step-subtitle">一句话说明</label><input id="step-subtitle" v-model="selectedStep.subtitle" class="input" maxlength="160" /></div>

            <template v-if="selectedStep.type === 'source'">
              <div class="field"><label class="field-label" for="source-select">数据源连接器</label><select id="source-select" v-model.number="pipeline.source_connector_id" class="select"><option v-for="connector in state.connectors" :key="connector.id" :value="connector.id">{{ connector.name }}</option></select></div>
              <div class="field"><label class="field-label" for="source-object">读取对象 <span class="field-hint">表 / 主题 / 文件</span></label><input id="source-object" v-model="selectedStep.config.object" class="input" placeholder="orders" /></div>
            </template>

            <template v-else-if="selectedStep.type === 'agent_map'">
              <div class="field"><label class="field-label" for="mapping">字段语义映射 <span class="field-hint">每行一条：原字段: 新字段</span></label><textarea id="mapping" v-model="mappingText" class="textarea code-textarea" rows="6" placeholder="amount: 订单金额&#10;channel: 来源渠道"></textarea></div>
              <div class="inspector-tip"><Sparkles :size="14" /><p>Agent 会在运行时把这些别名统一成标准字段名，并写入运行日志。</p></div>
            </template>

            <template v-else-if="selectedStep.type === 'filter'">
              <div class="inspector-two"><div class="field"><label class="field-label" for="filter-field">字段</label><input id="filter-field" v-model="selectedStep.config.field" class="input" placeholder="status" /></div><div class="field"><label class="field-label" for="filter-op">条件</label><select id="filter-op" v-model="selectedStep.config.op" class="select"><option value="eq">等于</option><option value="ne">不等于</option><option value="in">包含于</option><option value="gt">大于</option><option value="gte">大于等于</option><option value="lt">小于</option><option value="lte">小于等于</option><option value="contains">包含文本</option><option value="not_null">不为空</option></select></div></div>
              <div v-if="selectedStep.config.op !== 'not_null'" class="field"><label class="field-label" for="filter-value">比较值 <span class="field-hint">{{ selectedStep.config.op === 'in' ? '用逗号分隔' : '' }}</span></label><input id="filter-value" v-model="filterValueText" class="input" placeholder="已支付,已完成" /></div>
            </template>

            <template v-else-if="selectedStep.type === 'dedupe'">
              <div class="field"><label class="field-label" for="dedupe-keys">去重主键 <span class="field-hint">用逗号分隔</span></label><input id="dedupe-keys" v-model="dedupeKeysText" class="input" placeholder="order_id" /></div>
              <div class="inspector-tip"><CopyCheck :size="14" /><p>相同主键只保留第一条，适合增量同步的幂等保障。</p></div>
            </template>

            <template v-else-if="selectedStep.type === 'cast'">
              <div class="inspector-two"><div class="field"><label class="field-label" for="cast-field">字段</label><input id="cast-field" v-model="selectedStep.config.field" class="input" placeholder="amount" /></div><div class="field"><label class="field-label" for="cast-to">目标类型</label><select id="cast-to" v-model="selectedStep.config.to" class="select"><option value="decimal">小数</option><option value="integer">整数</option><option value="string">文本</option><option value="date">日期</option><option value="boolean">布尔</option></select></div></div>
            </template>

            <template v-else-if="selectedStep.type === 'derive'">
              <div class="field"><label class="field-label" for="derive-field">新字段名</label><input id="derive-field" v-model="selectedStep.config.field" class="input" placeholder="order_tier" /></div>
              <div class="inspector-two"><div class="field"><label class="field-label" for="derive-op">生成方式</label><select id="derive-op" v-model="selectedStep.config.operation" class="select"><option value="bucket">数值分桶</option><option value="concat">拼接字段</option></select></div><div class="field"><label class="field-label" for="derive-source">来源字段</label><input id="derive-source" v-model="selectedStep.config.source" class="input" placeholder="amount" /></div></div>
              <template v-if="selectedStep.config.operation === 'bucket'"><div class="field"><label class="field-label" for="derive-cuts">分桶阈值 <span class="field-hint">逗号分隔</span></label><input id="derive-cuts" v-model="cutsText" class="input" placeholder="100,500,1000" /></div><div class="field"><label class="field-label" for="derive-labels">分桶名称 <span class="field-hint">逗号分隔</span></label><input id="derive-labels" v-model="labelsText" class="input" placeholder="低客单,中客单,高客单,超高客单" /></div></template>
            </template>

            <template v-else-if="selectedStep.type === 'aggregate'">
              <div class="field"><label class="field-label" for="agg-group">分组字段 <span class="field-hint">逗号分隔</span></label><input id="agg-group" v-model="groupByText" class="input" placeholder="channel" /></div>
              <div class="inspector-two"><div class="field"><label class="field-label" for="agg-metric">度量字段</label><input id="agg-metric" v-model="selectedStep.config.metric" class="input" placeholder="amount" /></div><div class="field"><label class="field-label" for="agg-op">聚合方式</label><select id="agg-op" v-model="selectedStep.config.op" class="select"><option value="sum">求和</option><option value="avg">平均</option><option value="count">计数</option><option value="max">最大值</option><option value="min">最小值</option></select></div></div>
              <div class="field"><label class="field-label" for="agg-as">输出字段名</label><input id="agg-as" v-model="selectedStep.config.as" class="input" placeholder="gmv" /></div>
            </template>

            <template v-else-if="selectedStep.type === 'quality'">
              <div class="rule-head"><span class="field-label">质量规则</span><button class="btn btn-soft btn-xs" type="button" @click="addRule"><Plus :size="12" /> 添加规则</button></div>
              <div v-for="(rule, index) in pipeline.quality_rules" :key="index" class="rule-editor">
                <div class="rule-editor-top"><span>规则 {{ index + 1 }}</span><button type="button" aria-label="删除规则" @click="removeRule(index)"><Trash2 :size="13" /></button></div>
                <div class="inspector-two"><div class="field"><label class="field-label">字段</label><input v-model="rule.field" class="input input-sm" placeholder="order_id" /></div><div class="field"><label class="field-label">检查</label><select v-model="rule.rule" class="select input-sm"><option value="not_null">不为空</option><option value="unique">唯一</option><option value="min">不小于</option><option value="max">不大于</option><option value="regex">正则匹配</option></select></div></div>
                <div class="inspector-two"><div class="field"><label class="field-label">级别</label><select v-model="rule.level" class="select input-sm"><option value="error">强拦截</option><option value="warn">仅告警</option></select></div><div v-if="['min','max','regex'].includes(rule.rule)" class="field"><label class="field-label">{{ rule.rule === 'regex' ? '正则' : '阈值' }}</label><input v-model="rule.value" class="input input-sm" :placeholder="rule.rule === 'regex' ? '^TN' : '0'" /></div></div>
              </div>
              <p v-if="!pipeline.quality_rules.length" class="inspector-placeholder">点“添加规则”定义空值、唯一、范围等检查。</p>
            </template>

            <template v-else-if="selectedStep.type === 'sink'">
              <div class="field"><label class="field-label" for="sink-target">写入目标表</label><input id="sink-target" v-model="selectedStep.config.target" class="input" placeholder="dwd_order_fulfillment" @input="pipeline.target_name = selectedStep.config.target" /></div>
              <div class="inspector-tip"><HardDriveDownload :size="14" /><p>运行成功后，输出会自动出现在数据目录，并保留血缘关系与样例数据。</p></div>
            </template>

            <template v-else>
              <div class="inspector-tip"><Braces :size="14" /><p>该节点使用简单转换配置，运行时按字段原名处理。</p></div>
            </template>

            <div class="inspector-actions">
              <button class="btn btn-ghost btn-sm" type="button" :disabled="selectedStepIndex === 0" @click="moveStep(-1)"><ArrowUp :size="14" /> 上移</button>
              <button class="btn btn-ghost btn-sm" type="button" :disabled="selectedStepIndex === pipeline.steps.length - 1" @click="moveStep(1)"><ArrowDown :size="14" /> 下移</button>
              <button class="btn btn-danger btn-sm" type="button" :disabled="!canDeleteSelected" @click="removeSelected"><Trash2 :size="14" /> 删除</button>
            </div>
          </div>
        </template>

        <template v-else>
          <div class="inspector-head settings-head"><span class="inspector-node-icon settings-icon"><Settings2 :size="19" /></span><div><small>PIPELINE SETTINGS</small><h2>流水线设置</h2></div></div>
          <div class="inspector-body">
            <div class="field"><label class="field-label" for="pipeline-folder">业务域</label><input id="pipeline-folder" v-model="pipeline.folder" class="input" placeholder="交易域" /></div>
            <div class="field"><label class="field-label" for="pipeline-desc">描述</label><textarea id="pipeline-desc" v-model="pipeline.description" class="textarea" rows="3" /></div>
            <div class="inspector-two"><div class="field"><label class="field-label" for="pipeline-mode">运行模式</label><select id="pipeline-mode" v-model="pipeline.mode" class="select"><option value="batch">批量</option><option value="stream">实时微批</option><option value="agent">Agent 模式</option></select></div><div class="field"><label class="field-label" for="pipeline-target">目标表</label><input id="pipeline-target" v-model="pipeline.target_name" class="input" /></div></div>
            <div class="field"><label class="field-label" for="pipeline-schedule">调度计划</label><select id="pipeline-schedule" v-model="pipeline.schedule" class="select"><option value="手动触发">手动触发</option><option value="*/5 * * * *">每 5 分钟</option><option value="*/15 * * * *">每 15 分钟</option><option value="0 3 * * *">每天 03:00</option><option value="0 8 * * *">每天 08:00</option><option value="0 2 * * *">每天 02:00</option></select></div>
            <div class="setting-switch-row"><div><strong>启用定时调度</strong><span>按上面的计划由后端调度器自动触发</span></div><label class="switch"><input v-model="pipeline.schedule_enabled" type="checkbox" :disabled="pipeline.schedule === '手动触发'" aria-label="启用定时调度" /><i></i></label></div>
            <div class="field"><label class="field-label" for="pipeline-tags">标签 <span class="field-hint">用逗号分隔</span></label><input id="pipeline-tags" v-model="tagsText" class="input" placeholder="核心,实时,订单" /></div>
            <div class="setting-summary"><div><span>节点数量</span><strong>{{ pipeline.steps.length }}</strong></div><div><span>质量规则</span><strong>{{ pipeline.quality_rules.length }}</strong></div><div><span>数据源</span><strong>{{ connectorName }}</strong></div></div>
          </div>
        </template>
      </aside>
    </div>
  </div>

  <div v-else class="studio-loading panel"><span class="shimmer"></span><p>正在打开编排工作室…</p></div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowDown, ArrowLeft, ArrowUp, Braces, Check, CheckCircle2, ChevronDown, ChevronRight, ChevronUp, CopyCheck,
  Database, Filter, HardDriveDownload, Layers3, ListTree, LoaderCircle, Network, Play, Plus, Rocket, Save, Settings2,
  ShieldCheck, Sigma, SlidersHorizontal, Sparkles, Table2, TerminalSquare, Trash2, WandSparkles, Workflow,
} from 'lucide-vue-next'
import StatusPill from '../components/StatusPill.vue'
import { state, savePipeline, runPipeline, refreshAll, getPipeline, toast } from '../lib/store'
import { buildPreviewRows, inferDemoColumns } from '../lib/demo'
import { formatDuration, formatNumber, formatTime, modeLabel, timeAgo } from '../lib/format'

const route = useRoute()
const router = useRouter()
const NODE_W = 166
const NODE_H = 86
const GAP_X = 44
const GAP_Y = 92
const COLS = 4
const PAD_X = 26
const PAD_Y = 34
const arrowId = `arrow-${Math.random().toString(36).slice(2, 8)}`

const pipeline = ref(null)
const isNew = ref(true)
const dirty = ref(false)
const saving = ref(false)
const activeStepId = ref('')
const inspectorTab = ref('node')
const canvasMode = ref('canvas')
const runTab = ref('logs')
const consoleExpanded = ref(true)
const addMenuOpen = ref(false)
const latestRun = ref(null)
const consoleBody = ref(null)
let initializing = false

watch(pipeline, () => { if (!initializing && pipeline.value) dirty.value = true }, { deep: true, flush: 'sync' })

watch(() => state.runProgress ? `${state.runProgress.status}-${state.runProgress.activeStepIndex}-${state.runProgress.logs?.length || 0}` : '', () => {
  nextTick(() => {
    if (consoleBody.value) consoleBody.value.scrollTop = consoleBody.value.scrollHeight
    if (state.runProgress?.status === 'success' && state.runProgress.pipelineId === pipeline.value?.id) {
      const completedRun = state.runs.find((run) => run.id === state.runProgress.runId) || state.runs.find((run) => run.pipeline_id === pipeline.value.id)
      if (completedRun) latestRun.value = completedRun
      const fresh = getPipeline(pipeline.value.id)
      if (fresh) {
        initializing = true
        pipeline.value.last_run_at = fresh.last_run_at
        pipeline.value.last_run_status = fresh.last_run_status
        pipeline.value.success_rate = fresh.success_rate
        pipeline.value.avg_duration_ms = fresh.avg_duration_ms
        pipeline.value.updated_at = fresh.updated_at
        initializing = false
      }
    }
  })
})

const selectedStepIndex = computed(() => pipeline.value?.steps.findIndex((item) => item.id === activeStepId.value) ?? -1)
const selectedStep = computed(() => pipeline.value?.steps[selectedStepIndex.value] || null)
const isRunning = computed(() => Boolean(pipeline.value && state.runProgress?.pipelineId === pipeline.value.id && state.runProgress?.status === 'running'))
const currentLogs = computed(() => {
  if (state.runProgress?.pipelineId === pipeline.value?.id && state.runProgress?.logs?.length) return state.runProgress.logs
  return latestRun.value?.logs || []
})
const rowCount = computed(() => Math.max(Math.ceil((pipeline.value?.steps.length || 1) / COLS), 1))
const canvasWidth = computed(() => PAD_X * 2 + COLS * NODE_W + (COLS - 1) * GAP_X)
const canvasHeight = computed(() => Math.max(304, PAD_Y + rowCount.value * NODE_H + (rowCount.value - 1) * GAP_Y + 44))
const nodePosition = (index) => {
  const row = Math.floor(index / COLS)
  const col = index % COLS
  return { x: PAD_X + col * (NODE_W + GAP_X), y: PAD_Y + row * (NODE_H + GAP_Y) }
}
const edges = computed(() => {
  const steps = pipeline.value?.steps || []
  const list = []
  for (let index = 0; index < steps.length - 1; index += 1) {
    const a = nodePosition(index)
    const b = nodePosition(index + 1)
    const x1 = a.x + NODE_W
    const y1 = a.y + NODE_H / 2
    const x2 = b.x
    const y2 = b.y + NODE_H / 2
    const bend = Math.max(Math.abs(x2 - x1) * .45, 28)
    const d = x2 >= x1
      ? `M ${x1} ${y1} C ${x1 + bend} ${y1}, ${x2 - bend} ${y2}, ${x2} ${y2}`
      : `M ${x1} ${y1} C ${x1 + 28} ${y1 + 18}, ${x2 - 28} ${y2 - 18}, ${x2} ${y2}`
    let edgeState = ''
    if (isRunning.value) {
      if ((state.runProgress.activeStepIndex || 0) > index + 1) edgeState = 'done'
      else if ((state.runProgress.activeStepIndex || 0) === index + 1) edgeState = 'running'
    } else if (latestRun.value?.status === 'success') edgeState = 'done'
    list.push({ id: `${steps[index].id}-${steps[index + 1].id}`, d, state: edgeState })
  }
  return list
})
const connector = computed(() => state.connectors.find((item) => item.id === pipeline.value?.source_connector_id))
const connectorName = computed(() => connector.value?.name || '未选择')
const previewRows = computed(() => {
  if (!pipeline.value) return []
  if (connector.value?.config?.rows?.length) return connector.value.config.rows.slice(0, 6)
  return buildPreviewRows(pipeline.value)
})
const previewColumns = computed(() => inferDemoColumns(previewRows.value))
const estimatedRows = computed(() => connector.value?.row_sample_count || 56000)
const estimatedQuality = computed(() => (pipeline.value?.quality_rules?.length ? 98.6 : 100))

const addableNodes = [
  { type: 'filter', label: '过滤', hint: '按条件保留需要的行' }, { type: 'agent_map', label: 'Agent 语义映射', hint: '统一字段命名与口径' },
  { type: 'cast', label: '类型修正', hint: '转换金额、日期等类型' }, { type: 'dedupe', label: '主键去重', hint: '增量幂等保障' },
  { type: 'derive', label: '衍生字段', hint: '分桶、拼接新字段' }, { type: 'aggregate', label: '聚合汇总', hint: '按维度计算指标' },
  { type: 'quality', label: '质量门', hint: '空值、唯一、范围检查' }, { type: 'limit', label: '限制行数', hint: '只保留前 N 行' },
]
const iconMap = { source: Database, agent_map: Sparkles, filter: Filter, dedupe: CopyCheck, cast: Braces, derive: WandSparkles, aggregate: Sigma, quality: ShieldCheck, sink: HardDriveDownload, sort: Layers3, limit: Layers3, transform: Sparkles, mask: ShieldCheck }
const stepIcon = (type) => iconMap[type] || Sparkles
const typeLabel = (type) => ({ source: '数据源', agent_map: 'Agent 映射', filter: '过滤', dedupe: '去重', cast: '类型修正', derive: '衍生字段', aggregate: '聚合', quality: '质量门', sink: '写入目标', sort: '排序', limit: '限制', mask: '脱敏', transform: '转换' }[type] || '转换')

function blankPipeline() {
  return {
    id: null, name: '未命名数据流水线', description: '', folder: '默认空间', status: 'draft', schedule: '手动触发', schedule_enabled: false,
    mode: 'batch', tags: ['新建'], source_connector_id: state.connectors[0]?.id || null, target_name: 'dwd_new_dataset',
    steps: [
      { id: 'source', type: 'source', name: '读取数据源', subtitle: '抽取增量数据', config: { object: 'orders' } },
      { id: 'agent-map', type: 'agent_map', name: 'Agent 语义映射', subtitle: '统一字段命名', config: { mapping: { amount: '订单金额', channel: '来源渠道' } } },
      { id: 'quality', type: 'quality', name: '质量门', subtitle: '主键唯一 · 金额非负', config: {} },
      { id: 'sink', type: 'sink', name: '写入目标表', subtitle: 'dwd_new_dataset', config: { target: 'dwd_new_dataset' } },
    ],
    quality_rules: [{ field: 'order_id', rule: 'unique', level: 'error' }, { field: 'amount', rule: 'min', value: '0', level: 'warn' }],
    success_rate: 100, avg_duration_ms: 0, last_run_at: null, last_run_status: 'pending', updated_at: null,
  }
}
function clone(value) { return JSON.parse(JSON.stringify(value)) }

async function init() {
  addMenuOpen.value = false
  inspectorTab.value = 'node'
  runTab.value = 'logs'
  consoleExpanded.value = true
  initializing = true
  const idParam = route.params.id
  if (!idParam || idParam === 'new') {
    isNew.value = true
    pipeline.value = blankPipeline()
    const requested = state.connectors.find((item) => item.id === Number(route.query.connector))
    if (requested) {
      pipeline.value.source_connector_id = requested.id
      pipeline.value.steps[0].name = '读取 · ' + requested.name
      pipeline.value.steps[0].subtitle = requested.type + ' · ' + (requested.config?.object || 'orders')
      pipeline.value.tags = [requested.category, '新建']
    }
    activeStepId.value = pipeline.value.steps[0].id
    latestRun.value = null
  } else {
    let found = getPipeline(idParam)
    if (!found) {
      try { await refreshAll(); found = getPipeline(idParam) } catch (error) { found = null }
    }
    if (!found) {
      toast('没有找到这条流水线', 'error')
      router.replace('/app/pipelines')
      initializing = false
      return
    }
    isNew.value = false
    pipeline.value = clone(found)
    activeStepId.value = pipeline.value.steps[0]?.id || ''
    latestRun.value = state.runs.find((run) => run.pipeline_id === found.id) || null
  }
  pipeline.value.quality_rules = pipeline.value.quality_rules || []
  pipeline.value.tags = pipeline.value.tags || []
  initializing = false
  await nextTick()
  dirty.value = false
}
watch(() => route.params.id, init, { immediate: true })
onMounted(() => window.addEventListener('keydown', handleShortcut))
onBeforeUnmount(() => window.removeEventListener('keydown', handleShortcut))

function handleShortcut(event) {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') { event.preventDefault(); if (!saving.value) save() }
}
function selectStep(id) { activeStepId.value = id; inspectorTab.value = 'node' }
function nodeState(index) {
  if (!isRunning.value) {
    if (latestRun.value?.status === 'success' && pipeline.value?.id === latestRun.value.pipeline_id) return 'done'
    return ''
  }
  const active = state.runProgress.activeStepIndex || 0
  if (index < active || state.runProgress.status === 'success') return 'done'
  if (index === active) return 'running'
  return ''
}
function payload() {
  const p = pipeline.value
  return { name: p.name, description: p.description, folder: p.folder, status: p.status, schedule: p.schedule, schedule_enabled: Boolean(p.schedule_enabled), mode: p.mode, tags: p.tags.filter(Boolean), source_connector_id: p.source_connector_id, target_name: p.target_name, steps: clone(p.steps), quality_rules: clone(p.quality_rules) }
}

async function save(options = {}) {
  if (saving.value) return null
  if (!pipeline.value.name?.trim()) { toast('请先给流水线起个名字', 'warning'); return null }
  saving.value = true
  try {
    const wasNew = isNew.value
    const saved = await savePipeline(payload(), wasNew ? null : pipeline.value.id)
    initializing = true
    pipeline.value = clone(saved)
    initializing = false
    isNew.value = false
    dirty.value = false
    if (wasNew && saved?.id) {
      await router.replace(`/app/studio/${saved.id}`)
      toast('流水线已保存到工作室', 'success')
    } else if (!options.silent) toast('修改已保存', 'success')
    return saved
  } catch (error) {
    toast(error.message || '保存失败', 'error')
    return null
  } finally { saving.value = false }
}

async function publish() {
  pipeline.value.status = 'online'
  if (pipeline.value.schedule !== '手动触发') pipeline.value.schedule_enabled = true
  dirty.value = true
  const saved = await save({ silent: true })
  if (saved) toast(`“${saved.name}”已发布上线，按计划开始调度`, 'success')
}

async function run() {
  if (isRunning.value) return
  if (isNew.value || dirty.value) {
    const saved = await save({ silent: true })
    if (!saved) return
  }
  runTab.value = 'logs'
  consoleExpanded.value = true
  try {
    const result = await runPipeline(pipeline.value.id)
    latestRun.value = result
    if (result?.status === 'failed') toast(`运行失败：${result.error_message || '请查看日志'}`, 'error')
  } catch (error) { toast(error.message || '运行失败', 'error') }
}

function addNode(type) {
  const configs = {
    filter: { field: 'status', op: 'eq', value: '已支付' }, agent_map: { mapping: {} }, cast: { field: 'amount', to: 'decimal' }, dedupe: { keys: ['order_id'] },
    derive: { field: 'order_tier', operation: 'bucket', source: 'amount', cuts: [100, 500, 1000], labels: ['低客单', '中客单', '高客单', '超高客单'] },
    aggregate: { group_by: ['channel'], metric: 'amount', op: 'sum', as: 'gmv' }, quality: { rules: [] }, limit: { count: 100 }, sort: { field: 'order_id', direction: 'asc' },
  }
  const names = { filter: '过滤数据', agent_map: 'Agent 语义映射', cast: '类型修正', dedupe: '主键去重', derive: '衍生字段', aggregate: '聚合汇总', quality: '质量门', limit: '限制行数', sort: '排序' }
  const newStep = { id: `${type}-${Date.now().toString(36)}`, type, name: names[type] || '新节点', subtitle: '点击右侧配置', config: clone(configs[type] || {}) }
  const sinkIndex = pipeline.value.steps.findIndex((item) => item.type === 'sink')
  if (sinkIndex >= 0) pipeline.value.steps.splice(sinkIndex, 0, newStep)
  else pipeline.value.steps.push(newStep)
  activeStepId.value = newStep.id
  inspectorTab.value = 'node'
  addMenuOpen.value = false
  dirty.value = true
  toast(`已添加「${newStep.name}」节点`, 'info')
}
function moveStep(direction) {
  const index = selectedStepIndex.value
  const target = index + direction
  if (index < 0 || target < 0 || target >= pipeline.value.steps.length) return
  const steps = pipeline.value.steps
  ;[steps[index], steps[target]] = [steps[target], steps[index]]
  dirty.value = true
}
const canDeleteSelected = computed(() => {
  if (!selectedStep.value) return false
  return pipeline.value.steps.length > 2 && !['source', 'sink'].includes(selectedStep.value.type)
})
function removeSelected() {
  if (!canDeleteSelected.value) return
  const index = selectedStepIndex.value
  pipeline.value.steps.splice(index, 1)
  activeStepId.value = pipeline.value.steps[Math.max(0, index - 1)]?.id || ''
  dirty.value = true
}
function addRule() { pipeline.value.quality_rules.push({ field: 'order_id', rule: 'not_null', level: 'error' }); inspectorTab.value = 'node'; dirty.value = true }
function removeRule(index) { pipeline.value.quality_rules.splice(index, 1); dirty.value = true }
function ruleLabel(rule) {
  const map = { not_null: '不能为空', unique: '必须唯一', min: `不小于 ${rule.value ?? 0}`, max: `不大于 ${rule.value ?? 0}`, regex: `匹配 ${rule.value || '正则'}` }
  return map[rule.rule] || rule.rule
}
function formatCell(value) { if (value === null || value === undefined || value === '') return '—'; if (typeof value === 'number') return Number.isInteger(value) ? value.toLocaleString() : value.toFixed(2); return String(value) }
const mappingText = computed({
  get: () => Object.entries(selectedStep.value?.config?.mapping || {}).map(([key, value]) => `${key}: ${value}`).join('\n'),
  set: (value) => { if (!selectedStep.value) return; selectedStep.value.config = selectedStep.value.config || {}; selectedStep.value.config.mapping = Object.fromEntries(value.split(/\r?\n/).map((line) => line.split(/[:：]/).map((item) => item.trim())).filter((pair) => pair[0] && pair[1])) },
})
const filterValueText = computed({
  get: () => Array.isArray(selectedStep.value?.config?.value) ? selectedStep.value.config.value.join(', ') : (selectedStep.value?.config?.value ?? ''),
  set: (value) => { if (!selectedStep.value) return; selectedStep.value.config.op === 'in' ? (selectedStep.value.config.value = value.split(/[,，]/).map((item) => item.trim()).filter(Boolean)) : (selectedStep.value.config.value = value) },
})
const dedupeKeysText = computed({
  get: () => (selectedStep.value?.config?.keys || []).join(', '),
  set: (value) => { if (selectedStep.value) selectedStep.value.config.keys = value.split(/[,，]/).map((item) => item.trim()).filter(Boolean) },
})
const cutsText = computed({
  get: () => (selectedStep.value?.config?.cuts || []).join(', '),
  set: (value) => { if (selectedStep.value) selectedStep.value.config.cuts = value.split(/[,，]/).map((item) => Number(item.trim())).filter((item) => Number.isFinite(item)) },
})
const labelsText = computed({
  get: () => (selectedStep.value?.config?.labels || []).join(', '),
  set: (value) => { if (selectedStep.value) selectedStep.value.config.labels = value.split(/[,，]/).map((item) => item.trim()).filter(Boolean) },
})
const groupByText = computed({
  get: () => (selectedStep.value?.config?.group_by || []).join(', '),
  set: (value) => { if (selectedStep.value) selectedStep.value.config.group_by = value.split(/[,，]/).map((item) => item.trim()).filter(Boolean) },
})
const tagsText = computed({
  get: () => (pipeline.value?.tags || []).join(', '),
  set: (value) => { if (!pipeline.value) return; if (pipeline.value.tags === [...pipeline.value.tags]) { /* noop */ } pipeline.value.tags = value.split(/[,，]/).map((item) => item.trim()).filter(Boolean) },
})
</script>

<style scoped>
.studio-view { animation: studioIn .28s ease both; }
@keyframes studioIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
.studio-topline { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin-bottom: 13px; font-size: 11px; color: #8994AA; }
.back-link { display: inline-flex; align-items: center; gap: 5px; color: #657189; font-weight: 600; }
.back-link:hover { color: var(--cobalt); }
.studio-breadcrumb { font-family: var(--font-display); font-size: 10px; }
.studio-header { display: flex; align-items: flex-end; justify-content: space-between; gap: 22px; margin-bottom: 17px; }
.studio-title-block { min-width: 0; flex: 1; }
.studio-title-meta { display: flex; align-items: center; gap: 10px; margin-bottom: 5px; }
.studio-updated { color: #8B96AB; font-size: 10px; }
.studio-name-row { display: flex; align-items: center; gap: 12px; }
.studio-name-input { min-width: 0; width: min(100%, 680px); padding: 2px 0; border: 0; border-bottom: 1px solid transparent; background: transparent; color: var(--ink); font-size: clamp(26px, 2.9vw, 36px); font-weight: 760; line-height: 1.25; letter-spacing: -.045em; outline: none; transition: border-color .16s ease; }
.studio-name-input:hover, .studio-name-input:focus { border-bottom-color: var(--cobalt); }
.studio-shortcut { flex: 0 0 auto; color: #A0AABC; font-family: var(--font-display); font-size: 9px; }
.studio-actions { display: flex; align-items: center; gap: 8px; flex: 0 0 auto; }
.studio-layout { display: grid; grid-template-columns: minmax(0, 1fr) 326px; gap: 15px; align-items: start; }
.canvas-panel { min-width: 0; overflow: hidden; }
.canvas-head { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 15px 18px; }
.canvas-title { display: flex; align-items: center; gap: 10px; min-width: 0; }
.canvas-icon { width: 35px; height: 35px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 10px; background: var(--cobalt-soft); color: var(--cobalt); }
.canvas-title h2 { margin: 0; font-size: 15px; letter-spacing: -.02em; }
.canvas-title p { margin: 2px 0 0; color: #8994A9; font-size: 10px; }
.canvas-tools { display: flex; align-items: center; gap: 8px; }
.canvas-tools .segmented button { display: inline-flex; align-items: center; gap: 5px; min-height: 30px; font-size: 10px; }
.add-node-wrap { position: relative; z-index: 15; }
.add-node-wrap .btn { min-height: 34px; }
.add-node-menu { position: absolute; z-index: 17; right: 0; top: 42px; width: 258px; padding: 6px; border: 1px solid var(--line); border-radius: 14px; background: #fff; box-shadow: var(--shadow-md); }
.add-node-menu button { width: 100%; display: flex; align-items: center; gap: 9px; padding: 8px; border-radius: 9px; background: transparent; text-align: left; }
.add-node-menu button:hover { background: var(--paper); }
.add-node-menu button > span { width: 29px; height: 29px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 8px; background: #F0F3F9; color: #6A768D; }
.add-node-menu button > span.type-agent_map, .add-node-menu button > span.type-quality { background: var(--signal-soft); color: var(--signal); }
.add-node-menu button > span.type-source { background: var(--cobalt-soft); color: var(--cobalt); }
.add-node-menu button > div { min-width: 0; display: flex; flex-direction: column; gap: 1px; }
.add-node-menu strong { font-size: 11px; }
.add-node-menu small { color: #8C97AB; font-size: 9px; }
.menu-dismiss { position: fixed; inset: 0; z-index: 16; background: transparent; cursor: default; }

.canvas-workspace { position: relative; }
.studio-canvas { position: relative; background: #F2F5FB; border-top: 1px solid var(--line-soft); border-bottom: 1px solid var(--line-soft); overflow: hidden; }
.canvas-grid { position: absolute; inset: 0; background-image: radial-gradient(#C5CFDF 1px, transparent 1px); background-size: 22px 22px; opacity: .65; pointer-events: none; }
.studio-canvas::before { content: ""; position: absolute; inset: 0; background: radial-gradient(circle at 50% 30%, rgba(32, 56, 245, .07), transparent 60%); pointer-events: none; }
.canvas-meta-tag { position: absolute; z-index: 2; top: 12px; display: inline-flex; align-items: center; gap: 5px; font-family: var(--font-display); font-size: 8px; font-weight: 650; letter-spacing: .11em; color: #8B97AD; }
.canvas-meta-tag i { width: 5px; height: 5px; border-radius: 50%; background: var(--cobalt); }
.tag-source { left: 13px; }
.tag-sink { right: 13px; }
.tag-sink i { background: var(--signal); }
.canvas-scroll { position: relative; z-index: 1; overflow-x: auto; overflow-y: hidden; padding: 0 2px; }
.canvas-inner { position: relative; margin: 0 auto; min-width: 100%; }
.canvas-links { position: absolute; z-index: 0; left: 0; top: 0; overflow: visible; pointer-events: none; }
.canvas-edge { fill: none; stroke: #BBC6D9; stroke-width: 1.8; stroke-dasharray: 5 6; }
.canvas-edge.running { stroke: var(--cobalt); stroke-width: 2.4; animation: edgeDash .9s linear infinite; }
.canvas-edge.done { stroke: #27B57A; stroke-dasharray: none; opacity: .8; }
@keyframes edgeDash { to { stroke-dashoffset: -22; } }
.canvas-node { position: absolute; z-index: 2; height: 86px; padding: 11px 10px; display: flex; align-items: center; gap: 9px; border: 1px solid #D4DCEB; border-radius: 15px; background: #fff; color: var(--ink); text-align: left; box-shadow: 0 5px 12px rgba(28, 39, 72, .06); transition: border-color .18s ease, box-shadow .18s ease, transform .18s ease; }
.canvas-node:hover { border-color: #AAB8D2; transform: translateY(-1px); box-shadow: 0 9px 18px rgba(28, 39, 72, .1); }
.canvas-node.selected { border-color: var(--cobalt); box-shadow: 0 0 0 3px rgba(32, 56, 245, .13), 0 10px 20px rgba(32, 56, 245, .12); }
.canvas-node.type-source, .canvas-node.type-sink { background: linear-gradient(145deg, #fff, #F4F7FF); }
.canvas-node.type-agent_map, .canvas-node.type-quality { background: linear-gradient(145deg, #fff, #FFF8F4); }
.node-icon { width: 36px; height: 36px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 10px; background: #EEF2F9; color: #5E6B84; }
.type-source .node-icon, .type-sink .node-icon { background: var(--cobalt-soft); color: var(--cobalt); }
.type-agent_map .node-icon, .type-quality .node-icon { background: var(--signal-soft); color: var(--signal); }
.node-copy { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 2px; }
.node-copy small { font-family: var(--font-display); font-size: 7px; font-weight: 650; letter-spacing: .08em; color: #8A96AC; text-transform: uppercase; }
.node-copy strong { font-size: 11px; font-weight: 650; line-height: 1.35; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.node-copy em { color: #8590A6; font-size: 9px; font-style: normal; line-height: 1.35; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.node-number { position: absolute; right: 8px; top: 7px; font-family: var(--font-display); font-size: 8px; color: #A3ADBF; }
.node-running-ring { position: absolute; inset: -4px; border: 2px solid var(--cobalt); border-top-color: transparent; border-radius: 18px; animation: spin .85s linear infinite; pointer-events: none; }
.canvas-node.running { border-color: var(--cobalt); box-shadow: 0 0 0 4px rgba(32, 56, 245, .13); }
.canvas-node.done { border-color: #A8DEC6; }
.node-done-check { position: absolute; right: 7px; bottom: 7px; color: var(--success); }
.canvas-node.selected .node-done-check { display: none; }
.canvas-agent-tip { position: absolute; z-index: 2; right: 18px; bottom: 9px; display: flex; align-items: center; gap: 8px; max-width: 262px; padding: 6px 9px 6px 7px; border-radius: 10px; background: rgba(255, 255, 255, .86); border: 1px solid #DCE3EE; box-shadow: 0 6px 14px rgba(36, 49, 84, .06); backdrop-filter: blur(10px); }
.canvas-agent-tip > span { width: 26px; height: 26px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 8px; background: var(--signal-soft); color: var(--signal); }
.canvas-agent-tip small { display: block; font-family: var(--font-display); font-size: 7px; letter-spacing: .08em; color: var(--signal); font-weight: 700; }
.canvas-agent-tip p { margin: 1px 0 0; font-size: 9px; line-height: 1.35; color: #68748B; }
.canvas-legend { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; padding: 9px 15px; border-top: 1px solid rgba(215, 222, 235, .75); background: rgba(255, 255, 255, .62); color: #7D899F; font-size: 9px; }
.canvas-legend span { display: inline-flex; align-items: center; gap: 5px; }
.canvas-legend i { width: 7px; height: 7px; border-radius: 2px; }
.legend-io { background: var(--cobalt); } .legend-agent { background: var(--signal); } .legend-transform { background: #8E9BB1; }
.legend-hint { margin-left: auto; color: #9AA4B6; }
.run-banner { position: relative; display: flex; align-items: center; gap: 10px; padding: 11px 17px 13px; background: #EEF2FF; border-top: 1px solid #D7DFFF; overflow: hidden; }
.run-banner-orb { width: 30px; height: 30px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 9px; background: var(--cobalt); color: #fff; }
.run-banner strong { display: block; font-size: 11px; color: #1A2CBF; }
.run-banner p { margin: 2px 0 0; font-size: 10px; color: #5D6A93; }
.run-banner-progress { position: absolute; left: 0; right: 0; bottom: 0; height: 3px; background: rgba(32, 56, 245, .12); }
.run-banner-progress i { display: block; height: 100%; background: var(--cobalt); transition: width .28s ease; }

.studio-list-view { padding: 16px; display: flex; flex-direction: column; gap: 7px; }
.studio-list-row { display: grid; grid-template-columns: 32px 35px minmax(0, 1fr) 82px 80px 16px; align-items: center; gap: 10px; padding: 10px 12px; border: 1px solid var(--line-soft); border-radius: 12px; background: #fff; cursor: pointer; }
.studio-list-row:hover, .studio-list-row.selected { border-color: var(--cobalt); }
.studio-list-row.done { background: #F4FBF8; }
.studio-list-row.running { background: #F1F4FF; }
.list-index { font-family: var(--font-display); font-size: 9px; color: #99A4B8; text-align: center; }
.list-icon { width: 33px; height: 33px; display: inline-flex; align-items: center; justify-content: center; border-radius: 9px; background: #EEF2F9; color: #64718A; }
.list-icon.type-source, .list-icon.type-sink { background: var(--cobalt-soft); color: var(--cobalt); } .list-icon.type-agent_map, .list-icon.type-quality { background: var(--signal-soft); color: var(--signal); }
.studio-list-row > div { min-width: 0; }
.studio-list-row strong { font-size: 12px; }
.studio-list-row p { margin: 1px 0 0; color: #8A95AA; font-size: 10px; }
.list-type { color: #7F8BA2; font-size: 10px; }
.list-idle { color: #9AA5B8; font-size: 10px; }

.run-console { background: var(--ink); color: #fff; }
.console-head { min-height: 47px; padding: 0 14px; display: flex; align-items: center; justify-content: space-between; gap: 12px; border-bottom: 1px solid rgba(255, 255, 255, .08); }
.console-tabs { display: flex; align-items: center; gap: 2px; }
.console-tabs button { gap: 6px; min-height: 33px; padding: 0 10px; display: inline-flex; align-items: center; border-radius: 8px; background: transparent; color: #8D9AB5; font-size: 10px; font-weight: 600; }
.console-tabs button:hover { color: #fff; background: rgba(255, 255, 255, .06); }
.console-tabs button.active { background: rgba(255, 255, 255, .1); color: #fff; }
.console-tabs button > span { min-width: 17px; height: 17px; display: inline-flex; align-items: center; justify-content: center; border-radius: 99px; background: rgba(255, 255, 255, .11); font-family: var(--font-display); font-size: 8px; color: #C5CEE2; }
.console-status { display: flex; align-items: center; gap: 11px; }
.console-live { display: inline-flex; align-items: center; gap: 6px; color: #A7B4FF; font-family: var(--font-display); font-size: 9px; font-weight: 650; }
.console-live i { width: 6px; height: 6px; border-radius: 50%; background: #6A84FF; animation: pulseDot 1.1s infinite; }
.console-last { color: #8290AB; font-size: 9px; }
.console-toggle { width: 28px; height: 28px; display: inline-flex; align-items: center; justify-content: center; border-radius: 7px; background: transparent; color: #93A0B9; }
.console-toggle:hover { background: rgba(255, 255, 255, .08); color: #fff; }
.console-toggle svg { transition: transform .18s ease; }
.console-toggle svg.rotated { transform: rotate(180deg); }
.console-body { border-top: 0; }
.console-logs { height: 226px; overflow-y: auto; padding: 12px 16px 14px; background: #090E1A; font-family: var(--font-display); }
.console-line { display: grid; grid-template-columns: 67px 26px 132px minmax(0, 1fr) 50px; gap: 8px; align-items: baseline; padding: 4px 0; color: #B3BED5; font-size: 10px; line-height: 1.55; border-bottom: 1px solid rgba(255, 255, 255, .035); }
.console-line:last-of-type { border-bottom: 0; }
.log-time { color: #56647F; } .log-level { color: #4DDB9F; font-size: 8px; letter-spacing: .04em; } .log-step { color: #C6D0E5; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .log-message { color: #8F9DB9; overflow-wrap: anywhere; } .log-duration { color: #53617C; text-align: right; }
.console-line.error .log-level, .console-line.error .log-message { color: #FF8A75; }
.console-line.pending { opacity: .72; }
.console-empty { height: 100%; display: flex; align-items: center; justify-content: center; gap: 12px; color: #61708D; font-family: var(--font-sans); }
.console-empty strong { display: block; color: #A9B5CB; font-size: 12px; }
.console-empty p { margin: 4px 0 0; font-size: 10px; }
.console-cursor { display: flex; align-items: center; gap: 6px; padding-top: 7px; color: #697894; font-size: 9px; }
.console-cursor i { width: 6px; height: 11px; background: #6680FF; animation: blink 1s steps(1) infinite; }
@keyframes blink { 50% { opacity: 0; } }
.console-preview { padding: 12px 16px 15px; background: #090E1A; }
.preview-caption { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 8px; color: #70809D; font-size: 9px; }
.console-table-wrap { max-height: 204px; overflow: auto; border: 1px solid rgba(255, 255, 255, .09); border-radius: 9px; }
.console-table { width: 100%; min-width: 680px; border-collapse: collapse; }
.console-table th { padding: 8px 10px; text-align: left; background: #131C2E; color: #A9B6CE; font-family: var(--font-display); font-size: 9px; font-weight: 600; border-bottom: 1px solid rgba(255, 255, 255, .08); white-space: nowrap; }
.console-table th small { margin-left: 5px; color: #5F6F8C; font-size: 7px; font-weight: 400; }
.console-table td { padding: 7px 10px; border-bottom: 1px solid rgba(255, 255, 255, .045); color: #9DABC5; font-family: var(--font-display); font-size: 9px; white-space: nowrap; }
.console-table tr:last-child td { border-bottom: 0; }
.console-quality { display: grid; grid-template-columns: 175px minmax(210px, .9fr) minmax(240px, 1.1fr); gap: 17px; padding: 15px 17px; background: #090E1A; min-height: 214px; }
.quality-score-block { padding-right: 16px; border-right: 1px solid rgba(255, 255, 255, .09); display: flex; flex-direction: column; align-items: flex-start; }
.quality-score-label { color: #74839F; font-size: 9px; }
.quality-score-block > strong { margin: 7px 0 9px; font-family: var(--font-display); font-size: 43px; line-height: 1; letter-spacing: -.06em; color: #fff; }
.quality-score-block > strong small { margin-left: 3px; font-size: 10px; font-weight: 400; color: #7C8BA7; letter-spacing: 0; }
.quality-metrics { display: grid; grid-template-columns: 1fr 1fr; gap: 13px 16px; align-content: start; padding-right: 15px; border-right: 1px solid rgba(255, 255, 255, .09); }
.quality-metrics span { display: block; color: #74839F; font-size: 9px; }
.quality-metrics strong { display: block; margin-top: 4px; font-family: var(--font-display); font-size: 16px; color: #DCE4F2; letter-spacing: -.02em; }
.quality-rules-report h4 { margin: 0 0 8px; font-size: 10px; color: #AAB6CD; }
.rule-report-row { display: grid; grid-template-columns: 34px 104px 1fr 15px; gap: 7px; align-items: center; padding: 6px 0; border-bottom: 1px solid rgba(255, 255, 255, .055); }
.rule-report-row > span { padding: 2px 5px; border-radius: 4px; text-align: center; font-size: 8px; }
.rule-level-error { background: rgba(255, 91, 46, .16); color: #FF957D; } .rule-level-warn { background: rgba(235, 157, 57, .15); color: #F2B265; }
.rule-report-row code { color: #AAB9D4; font-family: var(--font-display); font-size: 9px; overflow: hidden; text-overflow: ellipsis; }
.rule-report-row p { margin: 0; color: #8796B2; font-size: 9px; }
.rule-report-row svg { color: #4AD9A0; }
.no-rules { margin: 8px 0 0; color: #71819D; font-size: 9px; line-height: 1.6; }

.inspector-panel { position: sticky; top: calc(var(--topbar-height) + 14px); max-height: calc(100vh - var(--topbar-height) - 28px); display: flex; flex-direction: column; overflow: hidden; }
.inspector-tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 3px; padding: 4px; background: #EEF1F7; border-bottom: 1px solid var(--line-soft); flex: 0 0 auto; }
.inspector-tabs button { min-height: 34px; display: inline-flex; align-items: center; justify-content: center; gap: 6px; border-radius: 8px; background: transparent; color: #7A869D; font-size: 10px; font-weight: 640; }
.inspector-tabs button.active { background: #fff; color: var(--ink); box-shadow: 0 2px 6px rgba(13, 19, 33, .08); }
.inspector-head { display: flex; align-items: center; gap: 10px; padding: 17px 18px 14px; border-bottom: 1px solid var(--line-soft); flex: 0 0 auto; }
.inspector-node-icon { width: 37px; height: 37px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 10px; background: #EDF1F8; color: #5E6B84; }
.inspector-node-icon.type-source, .inspector-node-icon.type-sink { background: var(--cobalt-soft); color: var(--cobalt); }
.inspector-node-icon.type-agent_map, .inspector-node-icon.type-quality { background: var(--signal-soft); color: var(--signal); }
.inspector-node-icon.settings-icon { background: var(--ink); color: #fff; }
.inspector-head > div { min-width: 0; flex: 1; }
.inspector-head small { display: block; color: #8C97AC; font-size: 9px; }
.inspector-head h2 { margin: 2px 0 0; font-size: 14px; letter-spacing: -.02em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.inspector-step-no { font-family: var(--font-display); font-size: 10px; font-weight: 650; color: #A0AABC; }
.inspector-body { flex: 1; overflow-y: auto; padding: 17px 18px 22px; display: flex; flex-direction: column; gap: 14px; }
.inspector-two { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.inspector-panel .input, .inspector-panel .select, .inspector-panel .textarea { font-size: 12px; }
.inspector-panel .input-sm { min-height: 36px; padding: 6px 8px; font-size: 11px; }
.code-textarea { font-family: var(--font-display); font-size: 11px !important; line-height: 1.65; }
.inspector-tip { display: flex; align-items: flex-start; gap: 8px; padding: 10px 11px; border-radius: 10px; background: #F3F6FC; color: #6D7991; }
.inspector-tip svg { flex: 0 0 auto; margin-top: 2px; color: var(--cobalt); }
.inspector-tip p { margin: 0; font-size: 10px; line-height: 1.6; }
.inspector-actions { display: flex; gap: 7px; margin-top: 2px; padding-top: 14px; border-top: 1px solid var(--line-soft); }
.inspector-actions .btn { flex: 1; padding: 0 8px; font-size: 10px; }
.rule-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.rule-editor { padding: 10px; border: 1px solid var(--line); border-radius: 11px; background: #FAFBFE; display: flex; flex-direction: column; gap: 8px; }
.rule-editor-top { display: flex; align-items: center; justify-content: space-between; color: #7B879E; font-size: 9px; font-weight: 650; }
.rule-editor-top button { width: 24px; height: 24px; display: inline-flex; align-items: center; justify-content: center; border-radius: 6px; background: transparent; color: #98A2B5; }
.rule-editor-top button:hover { background: var(--danger-soft); color: var(--danger); }
.inspector-placeholder { margin: 0; padding: 14px; border: 1px dashed #CDD5E4; border-radius: 10px; text-align: center; color: #8A95AA; font-size: 10px; }
.setting-switch-row { display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 11px 12px; border: 1px solid var(--line); border-radius: 11px; background: #FAFBFE; }
.setting-switch-row > div { min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.setting-switch-row strong { font-size: 11px; }
.setting-switch-row span { color: #8B96AB; font-size: 9px; line-height: 1.45; }
.setting-summary { display: grid; grid-template-columns: 1fr 1fr 1.4fr; gap: 8px; padding-top: 3px; }
.setting-summary > div { padding: 9px; border-radius: 9px; background: #F3F6FB; }
.setting-summary span { display: block; color: #8B96AA; font-size: 8px; }
.setting-summary strong { display: block; margin-top: 4px; font-size: 10px; line-height: 1.35; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.studio-loading { min-height: 300px; padding: 30px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; color: var(--muted); font-size: 12px; }
.studio-loading > span { width: 120px; height: 12px; border-radius: 99px; }

@media (max-width: 1250px) {
  .studio-layout { grid-template-columns: minmax(0, 1fr) 300px; }
}
@media (max-width: 1050px) {
  .studio-layout { grid-template-columns: 1fr; }
  .inspector-panel { position: static; max-height: none; }
  .inspector-body { max-height: 460px; }
}
@media (max-width: 760px) {
  .studio-header { align-items: stretch; flex-direction: column; }
  .studio-actions { width: 100%; }
  .studio-actions .btn { flex: 1; padding: 0 8px; }
  .studio-shortcut { display: none; }
  .canvas-head { align-items: flex-start; flex-direction: column; padding: 13px 14px; }
  .canvas-tools { width: 100%; justify-content: space-between; }
  .add-node-menu { right: auto; left: 0; }
  .canvas-legend { gap: 9px; }
  .legend-hint { display: none; }
  .console-head { align-items: flex-start; flex-direction: column; padding: 8px 10px; gap: 5px; }
  .console-status { width: 100%; justify-content: space-between; }
  .console-line { grid-template-columns: 58px 25px 95px minmax(0, 1fr); }
  .log-duration { display: none; }
  .console-quality { grid-template-columns: 1fr; }
  .quality-score-block, .quality-metrics { padding-right: 0; border-right: 0; padding-bottom: 12px; border-bottom: 1px solid rgba(255, 255, 255, .09); }
  .quality-metrics { border-bottom: 1px solid rgba(255, 255, 255, .09); }
  .preview-caption { flex-direction: column; gap: 2px; }
  .studio-list-row { grid-template-columns: 26px 31px minmax(0, 1fr) 70px 14px; }
  .list-type { display: none; }
  .inspector-body { max-height: none; }
}
</style>
