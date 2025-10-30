# JS SDK

Example (Node 18+):

```js
const { EdgeMemory } = require('./index');
const sdk = new EdgeMemory(process.env.API_KEY, 'http://localhost:8000');
(async () => {
  console.log(await sdk.remember('demo-agent', 'JS SDK example', {source: 'sdk'}));
  console.log(await sdk.recall('demo-agent', 'example'));
  console.log(await sdk.listMemories('demo-agent', 5));
})();
```
