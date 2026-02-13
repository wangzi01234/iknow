import { useState } from 'react'
import { type FC } from 'react'
import Sidebar from './components/layout/Sidebar'
import GitHubPage from './pages/github/GitHubPage'
import WeiboPage from './pages/weibo/WeiboPage'

function App() {
  const [activeModule, setActiveModule] = useState('github')

  const renderPage = () => {
    switch (activeModule) {
      case 'github':
        return <GitHubPage />
      case 'weibo':
        return <WeiboPage />
      case 'wechat':
        return <ComingSoonPage title="微信公众号文章获取" />
      case 'rss':
        return <ComingSoonPage title="RSS 网页订阅" />
      default:
        return <GitHubPage />
    }
  }

  return (
    <div className="app">
      <Sidebar activeModule={activeModule} onModuleChange={setActiveModule} />
      <main className="main-content">
        {renderPage()}
      </main>
    </div>
  )
}

interface ComingSoonPageProps {
  title: string
}

const ComingSoonPage: FC<ComingSoonPageProps> = ({ title }) => {
  return (
    <div className="coming-soon">
      <div className="coming-soon-content">
        <div className="coming-soon-icon">🚧</div>
        <h2>{title}</h2>
        <p>功能开发中，敬请期待...</p>
      </div>
    </div>
  )
}

export default App
