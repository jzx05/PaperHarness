// Scripted model for offline DeepSeek Harness tests: no network, no credentials.
//
// Loaded as a Cordis plugin row from a patch file. It registers a provider
// route whose model replays `config.responses` in order: each entry is either
// `{ calls: [{ name, arguments }] }` (tool calls) or `{ text }` (final answer).
// Every request is appended to `config.requestsPath` as one JSON line.
import { appendFileSync } from 'node:fs';

export const name = 'paperharness-scripted-model';
export const inject = ['llm'];

export async function apply(ctx, config) {
  let index = 0;
  const adapter = {
    providerInfo: provider => ({ id: provider, name: provider }),
    providerRetryPolicy: () => undefined,
    imageRequestPricing: () => undefined,
    imageRequestTarget: (_provider, _model, image) => ({
      width: image.width, height: image.height, maxBytes: image.bytes,
    }),
    listModels: async () => [],
    resolveModel: async (provider, model) => ({
      provider, id: model, name: model,
      inputModalities: ['text', 'image'],
      context: { contextWindow: 200000 },
    }),
    async prepareCall(provider, model) {
      return { model: await this.resolveModel(provider, model), stream: options => this.stream(options) };
    },
    async *stream(options) {
      if (config.requestsPath) appendFileSync(config.requestsPath, JSON.stringify(options) + '\n');
      const entry = config.responses[index++] ?? { text: 'done' };
      const blocks = entry.calls
        ? entry.calls.map((call, position) => ({
          type: 'tool-call', id: `call-${index}-${position}`, name: call.name,
          arguments: JSON.stringify(call.arguments ?? {}),
        }))
        : [{ type: 'text', text: entry.text ?? 'done' }];
      for (let position = 0; position < blocks.length; position++) {
        const block = blocks[position];
        yield { type: 'block-start', index: position, blockType: block.type };
        if (block.type === 'tool-call') {
          yield { type: 'tool-call-delta', index: position, id: block.id, name: block.name,
            argumentsDelta: block.arguments };
        } else {
          yield { type: 'text-delta', index: position, text: block.text };
        }
        yield { type: 'block-end', index: position, block };
      }
      yield { type: 'usage', usage: { inputTokens: 10, outputTokens: 5, totalTokens: 15 } };
      yield { type: 'finish', reason: { kind: entry.calls ? 'tool-calls' : 'stop' } };
    },
  };
  ctx.llm.registerAdapter([config.provider ?? 'paperharness-scripted'], adapter);
}
