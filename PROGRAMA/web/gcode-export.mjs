// Exportação verificada pelo backend local; fallback browser nunca afirma gravação.
const MARK = '; MESA3D_SIMULACAO_NAO_IMPRIMIR';
export async function saveGcode(text, filename, options = {}) {
  if (typeof text !== 'string' || !text.trim() || text.includes(MARK)) throw Error('G-code vazio ou experimental; exportação bloqueada.');
  const name = filename.toLowerCase().endsWith('.gcode') ? filename : filename + '.gcode';
  const local = options.local ?? (globalThis.window?.MESA_LOCAL_SERVER === true);
  if (!local) {
    const doc = options.document ?? globalThis.document;
    const urls = options.URL ?? globalThis.URL;
    const url = urls.createObjectURL(new Blob([text], { type: 'text/plain' }));
    const a = doc.createElement('a'); a.href = url; a.download = name;
    a.click(); setTimeout(() => urls.revokeObjectURL(url), 5000);
    return { confirmed: false, name };
  }
  const data = new TextEncoder().encode(text);
  const cryptoApi = options.crypto ?? globalThis.crypto;
  if (!cryptoApi?.subtle) throw Error('Não foi possível verificar o G-code; nenhum arquivo foi solicitado.');
  const hash = Array.from(new Uint8Array(await cryptoApi.subtle.digest('SHA-256', data)), x => x.toString(16).padStart(2, '0')).join('');
  const response = await (options.fetch ?? globalThis.fetch)('/api/exportar-gcode', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ nome: name, texto_gcode: text, sha256: hash }),
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok || result.ok !== true || result.sha256 !== hash ||
      result.bytes !== data.byteLength || typeof result.caminho !== 'string' || !result.caminho)
    throw Error(result.erro || 'A gravação não pôde ser confirmada. Confira a pasta Downloads antes de repetir.');
  return { confirmed: true, path: result.caminho, bytes: result.bytes, name: result.nome, sha256: result.sha256 };
}
