import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';

test('the unconfigured public preview has no enabled message controls', () => {
  const previous = { ...process.env };
  try {
    delete process.env.REACT_APP_API_URL;
    delete process.env.REACT_APP_SAME_ORIGIN_API;
    const ChatInterface = require('./ChatInterface').default;
    const html = renderToStaticMarkup(<ChatInterface settings={{model:'sample'}} />);
    expect(html).toContain('Preview only');
    expect(html).toMatch(/<input[^>]*placeholder="Chat unavailable in preview"[^>]*disabled/);
    expect(html).toMatch(/<button[^>]*disabled[^>]*>Send<\/button>/);
  } finally {
    process.env = previous;
  }
});
