import { Toaster as Sonner, type ToasterProps } from 'sonner'

import { useTheme } from '@/features/theme/theme-context'

export function Toaster(props: ToasterProps) {
  const { theme } = useTheme()
  return <Sonner theme={theme} richColors closeButton {...props} />
}
