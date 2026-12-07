# Conectar NotebookLM a un repositorio privado (vía Google Docs + Apps Script)

Guía genérica y sanitizada para convertir un repositorio **privado** de GitHub en una fuente de NotebookLM sin exponer secretos ni datos privados. El puente es un **Google Doc** que un script de Apps Script actualiza cada 15 minutos con el contenido de texto del repositorio, previamente filtrado.

> **Alcance:** documentación. No crea ni modifica código del arnés SDD, no toca `docs/memoria/estado-actual.md` y no ejecuta Git.
>
> **Marcadores a reemplazar antes de usar:** `<TU_USUARIO_GITHUB>`, `<NOMBRE_REPO_PRIVADO>`, `<ID_DEL_GOOGLE_DOC>`.

## Arquitectura en una línea

```
GitHub privado  ──(PAT de solo lectura)──►  Apps Script (cada 15 min)
        └─ filtra secretos/privados ─► Google Doc  ─►  NotebookLM (fuente)
```

Ventajas: NotebookLM solo ve el Google Doc (nunca el token ni el repositorio), el PAT es de **solo lectura** y el filtrado ocurre antes de escribir cualquier texto.

## Requisitos

- Cuenta de Google con acceso a **Google Docs** y **Apps Script**.
- Cuenta de GitHub con acceso al repositorio privado `<NOMBRE_REPO_PRIVADO>`.
- NotebookLM disponible en [notebooklm.google.com](https://notebooklm.google.com).
- Navegador actualizado; ningún dato del proyecto en esta guía.

---

## Paso 1 — Google Doc + GitHub Fine-grained PAT

### 1.1 Crear el Google Doc

1. Entra a [docs.google.com](https://docs.google.com) → **En blanco**.
2. Nómbralo de forma genérica, por ejemplo `Fuente privada del proyecto`.
3. Copia el **ID del documento** desde la URL:
   `https://docs.google.com/document/d/<ID_DEL_GOOGLE_DOC>/edit`
4. Compártelo **solo con tu cuenta** (sin "cualquiera con el enlace"). Será tu `<ID_DEL_GOOGLE_DOC>`.

### 1.2 Crear el PAT fine-grained

1. GitHub → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. **Repository access:** *Only select repositories* → `<NOMBRE_REPO_PRIVADO>`.
3. **Permissions** (mínimos, nada más):
   - **Contents:** `Read-only`
   - **Metadata:** `Read-only` *(obligatorio, se activa solo)*
4. Expiración corta (30–90 días) y un nombre identificable, por ejemplo `doc-sync-notebooklm`.
5. Genera el token y cópialo **una sola vez**. Nunca lo escribas en el repositorio, en el Google Doc ni en capturas.

> **Regla de privacidad:** el token vive únicamente en las *Script Properties* del proyecto de Apps Script. Si se filtra, revócalo de inmediato en GitHub y genera otro.

### 1.3 Verificar el PAT (opcional, terminal)

```bash
curl -s -H "Authorization: Bearer <TOKEN>" \
     -H "Accept: application/vnd.github+json" \
     https://api.github.com/repos/<TU_USUARIO_GITHUB>/<NOMBRE_REPO_PRIVADO>
```

Debe responder JSON del repositorio. Si responde `404`, el token no tiene acceso al repo (revisa la selección de repositorio).

---

## Paso 2 — Apps Script: leer el repo, filtrar y escribir el Doc

### 2.1 Crear el proyecto y habilitar la API

1. Abre el Google Doc → **Extensiones** → **Apps Script**.
2. Renombra el proyecto, por ejemplo `sync-repo-doc`.
3. En el editor, panel izquierdo → **Servicios** → **+** → **Google Docs API** → versión **v1** → **Agregar**.
4. (Recomendado) **Configuración del proyecto** → activa *Mostrar el archivo de manifiesto `appsscript.json`*.
5. Sustituye el contenido de `appsscript.json` por el siguiente y ajusta la zona horaria:

```json
{
  "timeZone": "America/Bogota",
  "runtimeVersion": "V8",
  "exceptionLogging": "STACKDRIVER",
  "dependencies": {
    "enabledAdvancedServices": [
      {
        "userSymbol": "Docs",
        "serviceId": "docs",
        "version": "v1"
      }
    ]
  },
  "oauthScopes": [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/script.external_request",
    "https://www.googleapis.com/auth/script.storage",
    "https://www.googleapis.com/auth/script.scriptapp"
  ]
}
```

### 2.2 Guardar el token en Script Properties

1. En Apps Script: **Configuración del proyecto** → **Propiedades de la secuencia de comandos** → **Agregar propiedad**.
2. Propiedad: `GITHUB_TOKEN` — Valor: el PAT del Paso 1.2.
3. Guarda. El token **no** debe aparecer en ningún archivo `.gs`, ni en el repositorio, ni en el Doc.

### 2.3 Código (`Codigo.gs`)

Pega este archivo completo y reemplaza los tres marcadores de `CONFIG`. El script es **incremental**: compara el SHA del último commit procesado, descarga solo los archivos cambiados y reemplaza únicamente el bloque de ese archivo dentro del Doc.

```javascript
/**
 * Sincroniza un repositorio privado de GitHub hacia un Google Doc.
 * Requisitos:
 *   - Servicio avanzado "Google Docs API v1" habilitado.
 *   - Propiedad de script GITHUB_TOKEN con un PAT fine-grained
 *     (Contents: Read-only, Metadata: Read-only).
 *
 * Garantías de privacidad:
 *   - Solo lectura del repositorio: nunca escribe en GitHub.
 *   - Filtra por ruta/extensión (.env, *.pem, *.key, *.db, *.sqlite, etc.).
 *   - Redacta patrones sospechosos de credenciales antes de escribir en el Doc.
 *   - El token nunca se escribe en el Doc ni en logs.
 */

const CONFIG = {
  GITHUB_OWNER: '<TU_USUARIO_GITHUB>',
  GITHUB_REPO: '<NOMBRE_REPO_PRIVADO>',
  GITHUB_BRANCH: 'main',
  DOC_ID: '<ID_DEL_GOOGLE_DOC>',

  API: 'https://api.github.com',
  STATE_KEY: 'SYNC_STATE_V1',
  MAX_FILES_PER_RUN: 10,      // archivos actualizados por ejecución
  MAX_CHARS_PER_FILE: 40000,  // recorte por archivo para no inflar el Doc
  MAX_FILE_BYTES: 200000,     // ignora archivos más grandes
  MAX_PENDING: 300,           // cola máxima para no crecer sin límite

  HEADER_FLAG: '«FUENTE: REPO PRIVADO»',
  HEADER_TEXT:
    '«FUENTE: REPO PRIVADO»\n' +
    'Documento generado automáticamente desde un repositorio privado. ' +
    'Contenido de texto filtrado: sin secretos, credenciales, bases de datos ni datos privados. ' +
    'No editar a mano: el script sobrescribe los bloques.\n\n',
};

// ---------- Punto de entrada ----------

/** Ejecuta la sincronización. Es la función que dispara el activador. */
function syncRepoToDoc() {
  const state = cargarEstado_();
  const head = obtenerHeadSha_();

  if (head !== state.scanSha) {
    state.scanSha = head;
    state.pending = listarCambios_(state);
    Logger.log('Nuevo commit %s. Cambios en cola: %s', head, state.pending.length);
  }

  if (!state.pending || state.pending.length === 0) {
    if (state.lastSyncedSha !== head) {
      state.lastSyncedSha = head;
      guardarEstado_(state);
    }
    return;
  }

  const lote = state.pending.slice(0, CONFIG.MAX_FILES_PER_RUN);
  lote.forEach(function (entry) {
    try {
      if (entry.deleted) {
        eliminarBloque_(entry.path);
      } else {
        escribirBloque_(entry.path, entry.sha);
      }
      if (entry.deleted) {
        delete state.files[entry.path];
      } else {
        state.files[entry.path] = entry.sha;
      }
    } catch (err) {
      Logger.log('ERROR en %s: %s', entry.path, err.message);
      // No se marca como actualizado: se reintenta en la siguiente ejecución.
      return;
    }
    state.pending = state.pending.filter(function (p) {
      return p.path !== entry.path;
    });
  });

  if (state.pending.length === 0) {
    state.lastSyncedSha = head;
  }
  guardarEstado_(state);
}

/** Utilidad manual: crea (o reemplaza) el activador de 15 minutos. */
function crearActivador15Min() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'syncRepoToDoc') {
      ScriptApp.deleteTrigger(t);
    }
  });
  ScriptApp.newTrigger('syncRepoToDoc').timeBased().everyMinutes(15).create();
  Logger.log('Activador creado: syncRepoToDoc cada 15 minutos.');
}

/** Utilidad manual: borra el estado para forzar una resincronización completa. */
function reiniciarEstado() {
  PropertiesService.getScriptProperties().deleteProperty(CONFIG.STATE_KEY);
  Logger.log('Estado borrado. La próxima ejecución reconstruye los bloques.');
}

// ---------- Estado ----------

function cargarEstado_() {
  const raw = PropertiesService.getScriptProperties().getProperty(CONFIG.STATE_KEY);
  if (!raw) {
    return { scanSha: '', lastSyncedSha: '', files: {}, pending: [] };
  }
  const s = JSON.parse(raw);
  return {
    scanSha: s.scanSha || '',
    lastSyncedSha: s.lastSyncedSha || '',
    files: s.files || {},
    pending: s.pending || [],
  };
}

function guardarEstado_(state) {
  if (state.pending.length > CONFIG.MAX_PENDING) {
    state.pending = state.pending.slice(0, CONFIG.MAX_PENDING);
  }
  PropertiesService.getScriptProperties()
    .setProperty(CONFIG.STATE_KEY, JSON.stringify(state));
}

// ---------- GitHub (solo lectura) ----------

function token_() {
  const token = PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN');
  if (!token) {
    throw new Error('Falta GITHUB_TOKEN en las Propiedades de la secuencia de comandos.');
  }
  return token;
}

function github_(path) {
  const res = UrlFetchApp.fetch(CONFIG.API + path, {
    method: 'get',
    headers: {
      Authorization: 'Bearer ' + token_(),
      Accept: 'application/vnd.github+json',
      'X-GitHub-Api-Version': '2022-11-28',
      'User-Agent': 'apps-script-doc-sync',
    },
    muteHttpExceptions: true,
  });
  const code = res.getResponseCode();
  if (code < 200 || code >= 300) {
    throw new Error('GitHub ' + code + ' en ' + path + ': ' + res.getContentText().slice(0, 200));
  }
  return JSON.parse(res.getContentText());
}

function repoBase_() {
  return '/repos/' + CONFIG.GITHUB_OWNER + '/' + CONFIG.GITHUB_REPO;
}

function obtenerHeadSha_() {
  return github_(repoBase_() + '/commits/' + encodeURIComponent(CONFIG.GITHUB_BRANCH)).sha;
}

function listarCambios_(state) {
  const tree = github_(
    repoBase_() + '/git/trees/' + encodeURIComponent(CONFIG.GITHUB_BRANCH) + '?recursive=1'
  );
  const vistos = {};
  const cambios = [];

  (tree.tree || []).forEach(function (item) {
    if (item.type !== 'blob') return;
    vistos[item.path] = true;
    if (!rutaPermitida_(item.path)) return;
    if (item.size && item.size > CONFIG.MAX_FILE_BYTES) return;
    if (state.files[item.path] === item.sha) return;
    cambios.push({ path: item.path, sha: item.sha, deleted: false });
  });

  Object.keys(state.files).forEach(function (path) {
    if (!vistos[path]) cambios.push({ path: path, sha: '', deleted: true });
  });

  cambios.sort(function (a, b) {
    return a.path < b.path ? -1 : a.path > b.path ? 1 : 0;
  });
  return cambios.slice(0, CONFIG.MAX_PENDING);
}

// ---------- Filtros de privacidad ----------

function rutaPermitida_(path) {
  const p = path.toLowerCase();

  // Segmentos excluidos (datos, builds, dependencias, entornos)
  const segmentosExcluidos = [
    '.git/', 'node_modules/', 'dist/', 'build/', 'coverage/',
    'venv/', '.venv/', '__pycache__/', 'backups/', 'respaldos/',
    'datos/', 'data/', 'database/', 'databases/', 'secrets/', 'secretos/',
    '.idea/', '.vscode/',
  ];
  if (segmentosExcluidos.some(function (s) { return p.indexOf(s) !== -1; })) return false;

  // Extensiones y nombres sensibles
  const extExcluidas = [
    '.env', '.pem', '.key', '.db', '.sqlite', '.sqlite3', '.mdf', '.bak',
    '.pfx', '.p12', '.jks', '.keystore', '.cer', '.crt', '.gpg', '.asc',
    '.zip', '.rar', '.7z', '.gz', '.tar',
    '.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.bmp',
    '.pdf', '.docx', '.xlsx', '.pptx', '.doc', '.xls', '.ppt',
    '.woff', '.woff2', '.ttf', '.eot', '.mp3', '.mp4', '.mov', '.avi',
    '.lock', '.map',
  ];
  if (extExcluidas.some(function (e) { return p.endsWith(e); })) return false;
  if (p.startsWith('.env')) return false;
  if (p.indexOf('id_rsa') !== -1 || p.indexOf('id_ed25519') !== -1) return false;

  return true;
}

function redactar_(texto) {
  let t = texto.replace(/\r\n/g, '\n');

  // Bloque de clave privada completo
  t = t.replace(
    /-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----/g,
    '[REDACTADO: clave privada]'
  );

  // Pares clave/valor con nombres sensibles
  t = t.replace(
    /^(\s*[A-Za-z0-9_.-]*(?:api[_-]?key|apikey|secret|token|password|passwd|pwd|credential|private[_-]?key)[A-Za-z0-9_.-]*\s*[:=]\s*).+$/gim,
    '$1[REDACTADO]'
  );

  // Tokens con formato conocido
  t = t.replace(/\bgh[pousr]_[A-Za-z0-9]{20,}\b/g, '[REDACTADO: token GitHub]');
  t = t.replace(/\bAKIA[0-9A-Z]{16}\b/g, '[REDACTADO: clave AWS]');
  t = t.replace(/\bxox[baprs]-[A-Za-z0-9-]{10,}\b/g, '[REDACTADO: token Slack]');
  t = t.replace(/\bsk-[A-Za-z0-9]{20,}\b/g, '[REDACTADO: clave API]');
  t = t.replace(/\bAIza[0-9A-Za-z_-]{35}\b/g, '[REDACTADO: clave Google]');

  // URLs con credenciales embebidas
  t = t.replace(/(https?:\/\/)[^\/\s:@]+:[^\/\s@]+@/g, '$1[REDACTADO]@');

  return t;
}

// ---------- Google Doc ----------

function textoDe_(doc) {
  const runs = [];
  (doc.body.content || []).forEach(function (el) {
    if (!el.paragraph || !el.paragraph.elements) return;
    el.paragraph.elements.forEach(function (pe) {
      if (pe.textRun && typeof pe.textRun.content === 'string') {
        runs.push({ start: pe.startIndex, end: pe.endIndex, text: pe.textRun.content });
      }
    });
  });
  let plano = '';
  const mapa = [];
  runs.forEach(function (r) {
    mapa.push({ planoInicio: plano.length, planoFin: plano.length + r.text.length, docInicio: r.start });
    plano += r.text;
  });
  const fin = doc.body.content[doc.body.content.length - 1];
  return { plano: plano, mapa: mapa, docFin: fin.endIndex };
}

function indiceDoc_(mapa, posicionPlana) {
  for (let i = 0; i < mapa.length; i++) {
    const m = mapa[i];
    if (posicionPlana >= m.planoInicio && posicionPlana < m.planoFin) {
      return m.docInicio + (posicionPlana - m.planoInicio);
    }
  }
  return -1;
}

function marcadorAbre_(path) { return '«ARCHIVO: ' + path + '»'; }
function marcadorCierra_(path) { return '«FIN: ' + path + '»'; }

function escribirBloque_(path, sha) {
  const blob = github_(repoBase_() + '/git/blobs/' + sha);
  if (!blob.content) return;

  let contenido = Utilities.newBlob(
    Utilities.base64Decode(blob.content), 'text/plain', path
  ).getDataAsString('UTF-8');

  if (!contenido) return;
  contenido = redactar_(contenido);
  if (contenido.length > CONFIG.MAX_CHARS_PER_FILE) {
    contenido = contenido.slice(0, CONFIG.MAX_CHARS_PER_FILE) +
      '\n\n[RECORTADO: ' + (contenido.length - CONFIG.MAX_CHARS_PER_FILE) + ' caracteres]';
  }

  const bloque = marcadorAbre_(path) + '\n' + contenido + '\n' + marcadorCierra_(path) + '\n';
  const doc = Docs.Documents.get(CONFIG.DOC_ID);
  const info = textoDe_(doc);
  const requests = asegurarCabecera_(info);

  const abre = info.plano.indexOf(marcadorAbre_(path));
  if (abre === -1) {
    // Bloque nuevo: insertar al final, antes del salto final del documento.
    const indice = Math.max(1, info.docFin - 1);
    requests.push({ insertText: { location: { index: indice }, text: '\n' + bloque } });
  } else {
    const cierra = info.plano.indexOf(marcadorCierra_(path), abre);
    if (cierra === -1) {
      throw new Error('Bloque sin cierre para ' + path + ' (revisa el Doc a mano).');
    }
    let inicio = indiceDoc_(info.mapa, abre);
    let fin = indiceDoc_(info.mapa, cierra + marcadorCierra_(path).length);
    fin = Math.min(fin + 1, info.docFin - 1); // incluye el salto del marcador de cierre
    if (inicio < 1 || fin <= inicio) {
      throw new Error('Rango inválido para ' + path + ' (' + inicio + '–' + fin + ').');
    }
    requests.push({ deleteContentRange: { range: { startIndex: inicio, endIndex: fin } } });
    requests.push({ insertText: { location: { index: inicio }, text: bloque } });
  }

  lanzarBatch_(requests);
}

function eliminarBloque_(path) {
  const doc = Docs.Documents.get(CONFIG.DOC_ID);
  const info = textoDe_(doc);
  const abre = info.plano.indexOf(marcadorAbre_(path));
  if (abre === -1) return;
  const cierra = info.plano.indexOf(marcadorCierra_(path), abre);
  if (cierra === -1) return;

  const inicio = indiceDoc_(info.mapa, abre);
  let fin = indiceDoc_(info.mapa, cierra + marcadorCierra_(path).length) + 1;
  fin = Math.min(fin, info.docFin - 1);
  if (inicio < 1 || fin <= inicio) return;

  lanzarBatch_([{ deleteContentRange: { range: { startIndex: inicio, endIndex: fin } } }]);
}

function asegurarCabecera_(info) {
  if (info.plano.indexOf(CONFIG.HEADER_FLAG) !== -1) return [];
  return [{ insertText: { location: { index: 1 }, text: CONFIG.HEADER_TEXT } }];
}

function lanzarBatch_(requests) {
  if (!requests.length) return;
  Docs.Documents.batchUpdate({ requests: requests }, CONFIG.DOC_ID);
}
```

### 2.4 Primera ejecución manual

1. Selecciona la función `syncRepoToDoc` → **Ejecutar**.
2. Autoriza los permisos (Docs + conexión externa). No es un permiso sobre GitHub: el PAT viaja solo en la cabecera HTTP.
3. Revisa **Ejecuciones** (Registro de ejecución) y luego el Google Doc. Debe aparecer la cabecera y un bloque `«ARCHIVO: …»` por cada archivo de texto permitido.
4. Si el Doc está vacío: revisa que `DOC_ID`, `GITHUB_OWNER`, `GITHUB_REPO` y `GITHUB_BRANCH` estén bien, y que el PAT vea el repositorio.

> **Advertencia:** nunca edites los bloques a mano; el script los sobrescribe. Si necesitas anotaciones, usa el Google Doc aparte o un comentario en NotebookLM.

---

## Paso 3 — Activador cada 15 minutos + NotebookLM

### 3.1 Crear el activador

1. Apps Script → **Activadores** (icono de reloj) → **Añadir activador**.
2. Función: `syncRepoToDoc`. Implementación: **Tiempo controlado**. Intervalo: **Cada 15 minutos**. Fallo de notificación: la que prefieras.
3. Guarda. También puedes ejecutar `crearActivador15Min()` una vez desde el editor para crear el mismo activador por código.
4. Confirma con **Ejecuciones** que las corridas automáticas terminan en `Completado`.

Apps Script limita la frecuencia mínima a 15 minutos y el tiempo total de ejecución diaria; con este volumen (pocos archivos por corrida) es suficiente. Si el repositorio es grande, sube `MAX_FILES_PER_RUN` solo si las corridas siguen terminando holgadamente.

### 3.2 Conectar el Google Doc en NotebookLM

1. Abre [notebooklm.google.com](https://notebooklm.google.com) y crea un cuaderno.
2. **Add source** → **Google Drive** (o pega la URL del Google Doc) → elige el documento del Paso 1.1.
3. Espera el procesamiento. NotebookLM indexa el contenido del Doc, **no** el repositorio.
4. Cuando el script actualice el Doc, vuelve a NotebookLM y **actualiza/recarga la fuente** (o retírala y agrégala de nuevo) para que el índice tome la versión nueva. NotebookLM no garantiza refresco automático de fuentes ya importadas.
5. Haz preguntas de prueba del tipo "¿qué dice el archivo X sobre Y?" y verifica que las citas apunten al Doc.

### 3.3 Verificación de extremo a extremo

1. Haz un cambio pequeño y no sensible en el repositorio (por ejemplo, una línea de un `README`).
2. Espera una corrida (≤15 min) o ejecuta `syncRepoToDoc` a mano.
3. El Doc debe mostrar el bloque de ese archivo actualizado, y el resto intacto.
4. Recarga la fuente en NotebookLM y comprueba que la respuesta cita el cambio.
5. Repite con un archivo prohibido (`.env`, `*.pem`, `*.db`): **no** debe existir bloque para él.

---

## Privacidad: lista de verificación obligatoria

- [ ] PAT **fine-grained** limitado a `<NOMBRE_REPO_PRIVADO>`, con **Contents** y **Metadata** en `Read-only`; sin permisos de escritura, acciones ni workflows.
- [ ] Token guardado solo en **Script Properties** (`GITHUB_TOKEN`); nunca en el repositorio, el Doc, capturas ni issues.
- [ ] Google Doc compartido únicamente con la cuenta dueña (sin enlace público).
- [ ] Repositorio privado; el script no se usa con repos públicos ajenos.
- [ ] Filtros de ruta activos: `.env*`, `*.pem`, `*.key`, `*.db`, `*.sqlite*`, respaldos, `node_modules/`, `dist/`, `build/` y binarios.
- [ ] Redacción de credenciales activa (claves privadas, `api_key`/`token`/`password`, tokens GitHub/AWS/Slack/API, URLs con credenciales).
- [ ] Revisión humana del Doc antes de conectarlo a NotebookLM; ningún dato real de clientes ni `<RUTAS-PRIVADAS>`.
- [ ] Rotación/revocación del PAT al vencer; si se sospecha filtración, revocar y regenerar.
- [ ] Registro de la habilitación (fecha, cuenta, alcance) en la documentación interna sanitaria del proyecto, sin secretos.

## Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `GitHub 404` | PAT sin acceso al repo o nombre/owner incorrecto | Revisar selección de repositorio y `CONFIG.GITHUB_OWNER/REPO`. |
| `GitHub 401` | Token vencido, revocado o mal pegado | Regenerar PAT y actualizar `GITHUB_TOKEN`. |
| `Falta GITHUB_TOKEN...` | Propiedad no creada o en otro proyecto | Crear la propiedad en el proyecto que corre `syncRepoToDoc`. |
| `Rango inválido` o `Bloque sin cierre` | Doc editado a mano o bloque a medias | Corregir/eliminar el bloque roto; si persiste, `reiniciarEstado()` y reejecutar. |
| El Doc no cambia | `scanSha` igual al HEAD (sin commits) o cola vacía | Ejecutar a mano; revisar **Ejecuciones**. Si hay error por archivo, se reintenta en la siguiente corrida. |
| NotebookLM no ve el cambio | Fuente ya importada sin refresco | Recargar/retirar y volver a agregar la fuente del Doc. |
| Corrida excede el tiempo | Repo muy grande en la primera sincronización | Bajar `MAX_FILES_PER_RUN`, subir temporalmente la frecuencia efectiva (varias corridas) y esperar la cola. |

## Límites conocidos

- El Doc contiene **texto**; no preserva formato Markdown ni binarios.
- Un archivo se recorta a `MAX_CHARS_PER_FILE`; los grandes quedan parciales con una nota `[RECORTADO]`.
- El estado vive en `ScriptProperties` (límite del servicio); si el repositorio crece mucho, considera dividir por carpetas o mover el estado a una hoja de cálculo.
- Apps Script ejecuta con **tu** cuenta: la fuente de verdad del acceso es el PAT, no los permisos del Doc.
- Esta guía no crea scripts del arnés (`scripts/ciclo-local.py`, etc.) ni modifica `docs/memoria/`.
