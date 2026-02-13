import { useState, type FC } from 'react'
import {
  Github,
  MessageCircle,
  Rss,
  X,
  ChevronRight,
  LayoutDashboard,
  Database,
  type LucideIcon,
} from 'lucide-react'
import './Sidebar.css'
import type { SidebarProps } from '@/types'

interface Module {
  id: string
  name: string
  icon: LucideIcon
  color: string
  description: string
  disabled?: boolean
}

const modules: Module[] = [
  { id: 'dashboard', name: '控制台', icon: LayoutDashboard, color: '#8b5cf6', description: '系统概览' },
  { id: 'github', name: 'GitHub 资源获取', icon: Github, color: '#24292e', description: '代码仓库资源' },
  { id: 'wechat', name: '微信公众号', icon: MessageCircle, color: '#07c160', description: '文章内容获取', disabled: true },
  { id: 'weibo', name: '微博内容获取', icon: MessageCircle, color: '#e6162d', description: '社交媒体内容' },
  { id: 'rss', name: 'RSS 订阅', icon: Rss, color: '#f59e0b', description: '网站内容订阅', disabled: true },
  { id: 'database', name: '数据管理', icon: Database, color: '#06b6d4', description: '数据库操作', disabled: true },
]

const Sidebar: FC<SidebarProps> = ({ activeModule, onModuleChange }) => {
  const [isCollapsed, setIsCollapsed] = useState(false)

  return (
    <aside className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
      <div className="sidebar-top">
        <div className="sidebar-header">
          <div className="logo" onClick={isCollapsed ? () => setIsCollapsed(false) : undefined}>
            <div className="logo-icon">
              <LayoutDashboard size={28} />
            </div>
            {!isCollapsed && (
              <div className="logo-text">
                <span className="logo-title">IKnow</span>
                <span className="logo-subtitle">知识管理系统</span>
              </div>
            )}
          </div>
          <button
            className={`toggle-btn ${isCollapsed ? 'collapsed-toggle' : ''}`}
            onClick={() => setIsCollapsed(!isCollapsed)}
            aria-label={isCollapsed ? '展开侧边栏' : '收起侧边栏'}
          >
            {isCollapsed ? <ChevronRight size={16} /> : <X size={18} />}
          </button>
        </div>
      </div>

      <nav className="sidebar-nav">
        <div className="nav-section">
          {!isCollapsed && <div className="section-title">功能模块</div>}
          <div className="nav-items">
            {modules.map((module) => (
              <button
                key={module.id}
                className={`nav-item ${activeModule === module.id ? 'active' : ''} ${module.disabled ? 'disabled' : ''}`}
                onClick={() => !module.disabled && onModuleChange(module.id)}
                disabled={module.disabled}
                title={module.disabled ? '功能开发中，敬请期待' : module.name}
                type="button"
              >
                <div className="nav-icon-wrapper" style={{ '--icon-color': module.color } as React.CSSProperties}>
                  <module.icon size={20} strokeWidth={2} />
                </div>
                {!isCollapsed && (
                  <div className="nav-content">
                    <span className="nav-name">{module.name}</span>
                    <span className="nav-description">{module.description}</span>
                  </div>
                )}
                {activeModule === module.id && !isCollapsed && (
                  <div className="nav-indicator" />
                )}
              </button>
            ))}
          </div>
        </div>
      </nav>

      <div className="sidebar-footer">
        {!isCollapsed && (
          <div className="footer-content">
            <div className="footer-brand">
              <span className="footer-logo">📚</span>
              <span className="footer-slogan">Build Knowledge, Together</span>
            </div>
            <div className="footer-divider" />
            <div className="footer-info">
              <span>Version 1.0.0</span>
              <span>© 2026 IKnow</span>
            </div>
          </div>
        )}
      </div>
    </aside>
  )
}

export default Sidebar
