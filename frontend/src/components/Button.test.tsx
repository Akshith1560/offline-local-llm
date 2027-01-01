import { test, expect } from '@jest/globals'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import Button from './Button'

test('renders a primary NVIDIA-green button with WCAG AA 44px height', () => {
  const html = renderToStaticMarkup(<Button variant="primary">Get Started</Button>)
  expect(html).toContain('Get Started')
  expect(html).toContain('bg-nvidia-green')   // NVIDIA Green primary accent
  expect(html).toContain('h-[44px]')         // 44px touch target
  expect(html).toContain('rounded-sm')       // 2px radius
  expect(html).toContain('text-nvidia-ink')  // on-primary = ink
})

test('renders an outline button with green hairline border', () => {
  const html = renderToStaticMarkup(<Button variant="outline">Read Docs</Button>)
  expect(html).toContain('border-nvidia-green')
  expect(html).toContain('bg-transparent') // default outline state is not filled
})

test('disabled button is grayed out and not interactive', () => {
  const html = renderToStaticMarkup(<Button variant="disabled">Disabled</Button>)
  expect(html).toContain('bg-nvidia-surface-soft')
  expect(html).toContain('text-nvidia-ash')
  expect(html).toContain('disabled')
})
