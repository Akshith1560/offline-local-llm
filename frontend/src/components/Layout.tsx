// Application shell: utility bar + sticky primary nav + page main + footer.
// Stacks dark-canvas chrome (header/footer) with canvas body per NVIDIA two-mode surface architecture.
import UtilityBar from './UtilityBar'
import PrimaryNav from './PrimaryNav'
import Footer from './Footer'

type Props = {
  children: React.ReactNode
}

export default function Layout({ children }: Props) {
  return (
    <div className="min-h-screen flex flex-col bg-nvidia-canvas text-nvidia-ink">
      <UtilityBar />
      <PrimaryNav />
      {children}
      <Footer />
    </div>
  )
}
