// NVIDIA utility bar: dark canvas, 32px, caption-sm, right-aligned locale/login/account.
export default function UtilityBar() {
  return (
    <div className="bg-nvidia-surface-dark text-nvidia-on-dark h-[32px] rounded-none px-[16px] text-[12px] font-normal leading-[1.25] flex items-center justify-between">
      <div className="hidden md:flex gap-[16px]">
        <span>Offline edition</span>
        <span>·</span>
        <span>Private AI</span>
      </div>
      <div className="flex gap-[12px]">
        <span>Offline edition</span>
        <span>·</span>
        <span>Preview</span>
        <span>·</span>
        <span>Session only</span>
      </div>
    </div>
  )
}
