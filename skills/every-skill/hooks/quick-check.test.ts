import { expect, test } from 'claude-code/testing'

const send = (text: string, more = {}) => ({ text, wait: false, origin: { kind: 'composer' }, ...more }) as any

test('a task gets a short note, a follow-up and small talk get none', async ($, on) => {
  on('prompt.submit', (_, e) => ({ text: e.text, context: e.context }))
  const first = await $.prompt.submit(send('my laptop got really slow, what can i do'))
  expect(first.context?.length).toBe(1)
  expect(first.context?.[0].includes('life/windows-pc-help')).toBe(true)
  expect(first.text).toBe('my laptop got really slow, what can i do')
  expect((await $.prompt.submit(send('my laptop is still slow'))).context).toBe(undefined)
  expect((await $.prompt.submit(send('yes please'))).context).toBe(undefined)
})
