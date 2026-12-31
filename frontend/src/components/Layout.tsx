// Application shell: utility bar + sticky primary nav + page main + footer.
// Stacks dark-canvas chrome (header/footer) with canvas body per NVIDIA two-mode surface architecture.
import UtilityBar from './UtilityBar'
import PrimaryNav from './PrimaryNav'
import Footer from './Footer'

export default function Layout({ children, go }: React.PropsWithChildren<import('../types').Navigation>) {
  return (
    <div className="min-h-screen flex flex-col bg-nvidia-canvas text-nvidia-ink">
      <UtilityBar />
      <PrimaryNav onSelect={go} />
      {children}
      <Footer />
    </div>
  )
}
