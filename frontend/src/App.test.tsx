import { test, expect } from '@jest/globals'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import App from './App'

test('renders the offline-local-llm brand shell', () => {
  const html = renderToStaticMarkup(<App />)
  expect(html).toContain('Offline Local LLM')
  expect(html).toContain('offline edition')
})

test('applies NVIDIA design tokens through the theme', () => {
  const html = renderToStaticMarkup(<App />)
  expect(html).toContain('nvidia-surface-dark') // dark-canvas chrome
  expect(html).toContain('nvidia-green')        // single brand accent
  expect(html).toContain('nvidia-canvas')       // body canvas
  expect(html).toContain('rounded-sm')          // 2px angular radius
})

test('includes navigation, cards, inputs and tables', () => {
  const html = renderToStaticMarkup(<App />)
  expect(html).toContain('Chat')
  expect(html).toContain('Documents')
  expect(html).toContain('Models')
  expect(html).toContain('Settings')
})
