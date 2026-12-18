// Generates samples.json: a machine-readable index of every sample in this
// repo so downstream consumers (e.g. the docs site) can render a styled,
// grouped, filterable catalog without scraping prose. samples-catalog.json is
// the hand-maintained editorial layer: collections explicitly publish and
// order standalone website samples, while families publish ordered,
// cross-language journeys such as workshops. Every discovered sample omitted
// from both stays repository-only.
//
// A "sample" is the shallowest README- or notebook-bearing directory under
// a category (nested apps inside a sample are folded into it). Titles come
// from the folder name; descriptions/tags are lifted from the curated README
// tables when a row links to the sample, else from the sample README's first
// paragraph.

import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import path from 'node:path'

const ROOT = path.resolve('.')
const LANGS = ['python', 'typescript', 'rust']
const IGNORED_DIRS = new Set(['__pycache__', 'node_modules', 'target', 'venv'])
const CATALOG_PATH = path.join(ROOT, 'samples-catalog.json')
const SAMPLE_METADATA_KEYS = new Set(['title', 'family', 'docs'])
const FAMILY_METADATA_KEYS = new Set([
  'kind',
  'title',
  'description',
  'level',
  'durationMinutes',
  'defaultImplementation',
  'implementationSources',
  'sections',
  'lessons',
  'samples',
])
const WORKSHOP_LEVELS = new Set(['beginner', 'intermediate', 'advanced'])
const WORKSHOP_IMPLEMENTATIONS = new Set(['assembly', 'sdk-extension', 'application'])
const WORKSHOP_IMPLEMENTATION_SOURCE_KEYS = new Set(['harness', 'sdk'])
const WORKSHOP_IMPLEMENTATION_VARIANT_KEYS = new Set(['path', 'region'])
const WORKSHOP_SECTION_STATUSES = new Set(['available', 'planned'])
const WORKSHOP_SECTION_KEYS = new Set([
  'id',
  'title',
  'description',
  'outcome',
  'level',
  'durationMinutes',
  'status',
  'topics',
])
const WORKSHOP_LESSON_KEYS = new Set([
  'id',
  'sectionId',
  'section',
  'title',
  'description',
  'story',
  'concepts',
  'walkthrough',
  'tryIt',
  'challenge',
  'checkpoint',
  'implementation',
  'sources',
])

const TITLE_WORDS = new Map(
  Object.entries({
    ab: 'A/B',
    a2a: 'A2A',
    ag: 'AG',
    agentcore: 'AgentCore',
    ai: 'AI',
    api: 'API',
    aws: 'AWS',
    cdk: 'CDK',
    copilotkit: 'CopilotKit',
    dsql: 'DSQL',
    fastapi: 'FastAPI',
    genai: 'GenAI',
    hitl: 'HITL',
    http: 'HTTP',
    hvac: 'HVAC',
    langgraph: 'LangGraph',
    llm: 'LLM',
    mailveri: 'MailVeri',
    mcp: 'MCP',
    nextjs: 'Next.js',
    nvidia: 'NVIDIA',
    rag: 'RAG',
    sdk: 'SDK',
    sql: 'SQL',
    sre: 'SRE',
    ui: 'UI',
    ux: 'UX',
    whatsapp: 'WhatsApp',
  })
)

const titleCase = (s) =>
  s
    .replace(/^\d+[-_]/, '')
    .replace(/[-_]+/g, ' ')
    .split(' ')
    .map((word) => TITLE_WORDS.get(word.toLowerCase()) ?? word.replace(/^\w/, (c) => c.toUpperCase()))
    .join(' ')
    .trim()

function cleanDescription(value) {
  const codeSpans = []
  const protectedValue = value.replace(/(`+)(.*?)\1/g, (_match, _fence, code) => {
    const index = codeSpans.push(code) - 1
    return `\uE000${index}\uE001`
  })
  const cleaned = protectedValue
    .replace(/<br\s*\/?>/gi, ' ')
    .replace(/<[^>]+>/g, '')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/\*\*([^*\n]+)\*\*/g, '$1')
    .replace(/__([^_\n]+)__/g, '$1')
    .replace(/(^|[\s(])\*([^*\n]+)\*(?=$|[\s).,!?;:])/g, '$1$2')
    .replace(/(^|[\s(])_([^_\n]+)_(?=$|[\s).,!?;:])/g, '$1$2')
    .replace(/\uE000(\d+)\uE001/g, (_match, index) => codeSpans[Number(index)])
    .replace(/\s+/g, ' ')
    .trim()
  if (cleaned.length <= 240) return cleaned
  const prefix = cleaned.slice(0, 239)
  const boundary = prefix.lastIndexOf(' ')
  return `${prefix.slice(0, boundary > 160 ? boundary : 239).replace(/[,:;.!-]+$/, '')}…`
}

// ── collect every directory that has a README.md, under a language dir ──
function walkDirs(dir, acc = []) {
  const entries = readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))
  for (const entry of entries) {
    if (!entry.isDirectory()) continue
    if (entry.name.startsWith('.') || IGNORED_DIRS.has(entry.name)) continue
    const full = path.join(dir, entry.name)
    acc.push(full)
    walkDirs(full, acc)
  }
  return acc
}

const hasReadme = (d) => existsSync(path.join(d, 'README.md'))
const hasNotebook = (d) => readdirSync(d).some((f) => f.endsWith('.ipynb'))
const rel = (d) => path.relative(ROOT, d).split(path.sep).join('/')

// A category root is exactly `<lang>/<category>` — never a sample itself.
const isCategoryRoot = (relPath) => /^[a-z]+\/[^/]+$/.test(relPath)
const isCategoryDir = (name) => /^\d+[-_]/.test(name) || name === 'migration'

// A handful of category labels want casing the title-caser can't infer.
const LABEL_OVERRIDES = { 'ux-demos': 'UX Demos' }

// ── parse category README tables into a { resolvedPath -> {description, tags} } map ──
// Rows look like: | [`folder`](./path/) | Feature | Description |  (2 or 3 cols)
function buildEnrichment(categoryDirs) {
  const map = new Map()
  for (const dir of categoryDirs) {
    if (!existsSync(path.join(dir, 'README.md'))) continue
    const md = readFileSync(path.join(dir, 'README.md'), 'utf8')
    for (const line of md.split('\n')) {
      const m = line.match(/^\|\s*\[[^\]]*\]\(([^)]+)\)\s*\|(.*)\|\s*$/)
      if (!m) continue
      if (!m[1].startsWith('./')) continue
      const href = m[1].slice(2).replace(/\/$/, '')
      const cells = m[2].split('|').map((c) => c.trim())
      const description = cells[cells.length - 1]
      const tags =
        cells.length > 1
          ? cells
              .slice(0, -1)
              .join(', ')
              .replace(/`/g, '')
              .split(',')
              .map((t) => t.trim())
              .filter(Boolean)
          : []
      const resolved = rel(path.resolve(dir, href))
      if (!description) continue
      if (map.has(resolved)) throw new Error(`duplicate catalog metadata for ${resolved}`)
      map.set(resolved, { description, tags })
    }
  }
  return map
}

// First real paragraph of a README, minus the H1, as a one-line fallback blurb.
function readmeBlurb(dir) {
  const md = readFileSync(path.join(dir, 'README.md'), 'utf8')
  const lines = md.split('\n')
  let started = false
  const para = []
  for (const raw of lines) {
    const line = raw.trim()
    if (line.startsWith('#')) {
      started = true
      continue
    }
    if (!started) continue
    if (!line) {
      if (para.length) break
      continue
    }
    if (line.startsWith('>') || line.startsWith('![') || line.startsWith('|') || line.startsWith('<')) continue
    para.push(line)
  }
  return para.join(' ')
}

const categoryDirs = LANGS.flatMap((language) =>
  existsSync(path.join(ROOT, language))
    ? readdirSync(path.join(ROOT, language), { withFileTypes: true })
        .filter((entry) => entry.isDirectory() && isCategoryDir(entry.name))
        .map((entry) => path.join(ROOT, language, entry.name))
        .sort((a, b) => a.localeCompare(b))
    : []
)
const allDirs = categoryDirs.flatMap((dir) => [dir, ...walkDirs(dir)])
const enrichment = buildEnrichment(categoryDirs)

// Greedy shallowest-first selection: a README or notebook dir is a sample
// unless it sits inside an already-selected sample (its nested apps fold in).
const candidates = allDirs
  .map(rel)
  .filter((r) => {
    const d = path.join(ROOT, r)
    return (hasReadme(d) || hasNotebook(d)) && !isCategoryRoot(r)
  })
  .sort((a, b) => a.split('/').length - b.split('/').length || a.localeCompare(b))

const selected = []
for (const r of candidates) {
  if (selected.some((s) => r === s || r.startsWith(s + '/'))) continue
  selected.push(r)
}

// Keep the existing version 1 fields stable; the catalog mode and editorial
// fields are additive.
const baseSamples = selected
  .map((r) => {
    const parts = r.split('/')
    const language = parts[0]
    const categoryDir = parts[1]
    const dir = path.join(ROOT, r)
    const readme = hasReadme(dir)
    const notebooks = readdirSync(dir)
      .filter((file) => file.endsWith('.ipynb'))
      .sort()
    if (!readme && notebooks.length > 1) {
      throw new Error(`${r} has multiple notebooks but no root README.md to index them`)
    }
    const notebook = notebooks[0]
    const enrich = enrichment.get(r)
    const categoryId = categoryDir.replace(/^\d+[-_]/, '')
    return {
      id: r,
      language,
      category: categoryId,
      categoryLabel: LABEL_OVERRIDES[categoryId] ?? titleCase(categoryDir),
      title: titleCase(parts[parts.length - 1]),
      description: cleanDescription(enrich?.description || (readme ? readmeBlurb(dir) : '')),
      tags: enrich?.tags ?? [],
      path: r,
      url: `https://github.com/strands-agents/samples/tree/main/${r}`,
      ...(notebook ? { notebook } : {}),
    }
  })
  .sort((a, b) => a.id.localeCompare(b.id))

function deriveSlug(sample) {
  const segments = sample.path.split('/')
  const categoryDir = segments[1]
  const categorySegments = /^\d+[-_]/.test(categoryDir)
    ? []
    : [categoryDir.replace(/^\d+[-_]/, '')]
  return [
    segments[0],
    ...categorySegments,
    ...segments.slice(2).map((segment) => segment.replace(/^\d+[-_]/, '')),
  ].join('/')
}

function assertObject(value, label) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    throw new Error(`${label} must be an object`)
  }
}

function assertOnlyKeys(value, allowed, label) {
  for (const key of Object.keys(value)) {
    if (!allowed.has(key)) throw new Error(`${label} has unsupported field: ${key}`)
  }
}

function assertNonEmptyString(value, label) {
  if (typeof value !== 'string' || !value.trim()) throw new Error(`${label} must be a non-empty string`)
}

function validateStringArray(value, label) {
  if (!Array.isArray(value) || value.length === 0) {
    throw new Error(`${label} must be a non-empty array`)
  }
  const seenValues = new Set()
  for (const item of value) {
    assertNonEmptyString(item, `${label} entry`)
    if (seenValues.has(item)) throw new Error(`${label} contains duplicate value: ${item}`)
    seenValues.add(item)
  }
  return [...value]
}

function validateDocs(value, sampleId) {
  if (!Array.isArray(value) || value.length === 0) {
    throw new Error(`${sampleId}.docs must be a non-empty array`)
  }
  return value.map((doc, index) => {
    const label = `${sampleId}.docs[${index}]`
    assertObject(doc, label)
    assertOnlyKeys(doc, new Set(['label', 'url']), label)
    assertNonEmptyString(doc.label, `${label}.label`)
    assertNonEmptyString(doc.url, `${label}.url`)
    let url
    try {
      url = new URL(doc.url)
    } catch {
      throw new Error(`${label}.url must be an absolute URL`)
    }
    if (url.protocol !== 'https:') {
      throw new Error(`${label}.url must use https`)
    }
    return { label: doc.label, url: doc.url }
  })
}

function validateSafeRelativePath(value, label) {
  assertNonEmptyString(value, label)
  if (
    value.includes('\0') ||
    value.includes('\\') ||
    path.posix.isAbsolute(value) ||
    path.win32.isAbsolute(value) ||
    path.posix.normalize(value) !== value ||
    value.split('/').some((segment) => !segment || segment === '.' || segment === '..')
  ) {
    throw new Error(`${label} must be a safe relative path using forward slashes`)
  }
  return value
}

function validateWorkshopRegion(sourceFile, region, label) {
  assertNonEmptyString(region, label)
  if (!/^[a-z0-9][a-z0-9-]*$/.test(region)) {
    throw new Error(`${label} must be a lowercase slug`)
  }

  const source = readFileSync(sourceFile, 'utf8')
  const markers = source
    .split(/\r?\n/)
    .map((line, index) => ({ line: line.trim(), number: index + 1 }))
    .filter(({ line }) => line.includes(`workshop-region ${region}:`))
  const starts = markers.filter(({ line }) => /:start$/.test(line))
  const ends = markers.filter(({ line }) => /:end$/.test(line))
  if (starts.length !== 1 || ends.length !== 1) {
    throw new Error(
      `${label} must have exactly one workshop-region ${region}:start and one workshop-region ${region}:end marker`
    )
  }
  if (starts[0].number >= ends[0].number) {
    throw new Error(`${label} end marker must follow its start marker`)
  }

  return region
}

function readCatalog() {
  if (!existsSync(CATALOG_PATH)) {
    throw new Error('samples-catalog.json is required to define website collections')
  }

  let catalog
  try {
    catalog = JSON.parse(readFileSync(CATALOG_PATH, 'utf8'))
  } catch (error) {
    throw new Error(`unable to parse samples-catalog.json: ${error.message}`)
  }
  assertObject(catalog, 'samples-catalog.json')
  assertOnlyKeys(catalog, new Set(['version', 'collections', 'families', 'samples']), 'samples-catalog.json')
  if (catalog.version !== 1) throw new Error('samples-catalog.json.version must be 1')
  if (!Array.isArray(catalog.collections)) throw new Error('samples-catalog.json.collections must be an array')
  if (catalog.families !== undefined) assertObject(catalog.families, 'samples-catalog.json.families')
  assertObject(catalog.samples, 'samples-catalog.json.samples')
  return catalog
}

function validateCatalog(catalog, discoveredSamples) {
  const discoveredIds = new Set(discoveredSamples.map((sample) => sample.id))
  const discoveredById = new Map(discoveredSamples.map((sample) => [sample.id, sample]))

  const collectionIds = new Set()
  const membership = new Map()
  const collections = catalog.collections.map((collection, index) => {
    const label = `samples-catalog.json.collections[${index}]`
    assertObject(collection, label)
    assertOnlyKeys(collection, new Set(['id', 'label', 'description', 'samples']), label)
    assertNonEmptyString(collection.id, `${label}.id`)
    if (!/^[a-z0-9][a-z0-9-]*$/.test(collection.id)) {
      throw new Error(`${label}.id must be a lowercase slug`)
    }
    if (collectionIds.has(collection.id)) throw new Error(`duplicate collection id: ${collection.id}`)
    collectionIds.add(collection.id)
    assertNonEmptyString(collection.label, `${label}.label`)
    if (collection.description !== undefined) {
      assertNonEmptyString(collection.description, `${label}.description`)
    }
    const sampleIds = validateStringArray(collection.samples, `${label}.samples`)
    for (const sampleId of sampleIds) {
      if (!discoveredIds.has(sampleId)) {
        throw new Error(`${label}.samples references unknown sample: ${sampleId}`)
      }
      if (membership.has(sampleId)) {
        throw new Error(`${sampleId} belongs to more than one website collection`)
      }
      membership.set(sampleId, collection.id)
    }
    return {
      id: collection.id,
      label: collection.label,
      ...(collection.description ? { description: collection.description } : {}),
      samples: sampleIds,
    }
  })

  const familyPublishedIds = new Set()
  const families = {}
  for (const [familyId, family] of Object.entries(catalog.families ?? {})) {
    const label = `samples-catalog.json.families[${JSON.stringify(familyId)}]`
    if (!/^[a-z0-9][a-z0-9-]*$/.test(familyId)) {
      throw new Error(`${label} key must be a lowercase slug`)
    }
    assertObject(family, label)
    assertOnlyKeys(family, FAMILY_METADATA_KEYS, label)
    assertNonEmptyString(family.kind, `${label}.kind`)
    if (family.kind !== 'workshop') {
      throw new Error(`${label}.kind must be "workshop"`)
    }
    assertNonEmptyString(family.title, `${label}.title`)
    assertNonEmptyString(family.description, `${label}.description`)
    assertNonEmptyString(family.level, `${label}.level`)
    if (!WORKSHOP_LEVELS.has(family.level)) {
      throw new Error(`${label}.level must be beginner, intermediate, or advanced`)
    }
    if (!Number.isInteger(family.durationMinutes) || family.durationMinutes <= 0) {
      throw new Error(`${label}.durationMinutes must be a positive integer`)
    }
    if (family.defaultImplementation !== 'harness') {
      throw new Error(`${label}.defaultImplementation must be "harness"`)
    }

    if (family.sections !== undefined && !Array.isArray(family.sections)) {
      throw new Error(`${label}.sections must be an array`)
    }
    const sectionIds = new Set()
    const sectionTitles = new Map()
    const sections = (family.sections ?? []).map((section, index) => {
      const sectionLabel = `${label}.sections[${index}]`
      assertObject(section, sectionLabel)
      assertOnlyKeys(section, WORKSHOP_SECTION_KEYS, sectionLabel)
      assertNonEmptyString(section.id, `${sectionLabel}.id`)
      if (!/^[a-z0-9][a-z0-9-]*$/.test(section.id)) {
        throw new Error(`${sectionLabel}.id must be a lowercase slug`)
      }
      if (sectionIds.has(section.id)) {
        throw new Error(`${label}.sections contains duplicate id: ${section.id}`)
      }
      sectionIds.add(section.id)
      assertNonEmptyString(section.title, `${sectionLabel}.title`)
      if (sectionTitles.has(section.title)) {
        throw new Error(`${label}.sections contains duplicate title: ${section.title}`)
      }
      sectionTitles.set(section.title, section.id)
      assertNonEmptyString(section.description, `${sectionLabel}.description`)
      assertNonEmptyString(section.outcome, `${sectionLabel}.outcome`)
      assertNonEmptyString(section.level, `${sectionLabel}.level`)
      if (!WORKSHOP_LEVELS.has(section.level)) {
        throw new Error(`${sectionLabel}.level must be beginner, intermediate, or advanced`)
      }
      if (!Number.isInteger(section.durationMinutes) || section.durationMinutes <= 0) {
        throw new Error(`${sectionLabel}.durationMinutes must be a positive integer`)
      }
      assertNonEmptyString(section.status, `${sectionLabel}.status`)
      if (!WORKSHOP_SECTION_STATUSES.has(section.status)) {
        throw new Error(`${sectionLabel}.status must be available or planned`)
      }
      const topics =
        section.topics === undefined ? undefined : validateStringArray(section.topics, `${sectionLabel}.topics`)
      return {
        id: section.id,
        title: section.title,
        description: section.description,
        outcome: section.outcome,
        level: section.level,
        durationMinutes: section.durationMinutes,
        status: section.status,
        ...(topics ? { topics } : {}),
      }
    })
    if (family.sections !== undefined && sections.length === 0) {
      throw new Error(`${label}.sections must be a non-empty array`)
    }
    const sectionsById = new Map(sections.map((section) => [section.id, section]))
    const sectionOrderById = new Map(sections.map((section, index) => [section.id, index]))

    assertObject(family.samples, `${label}.samples`)
    const languageEntries = Object.entries(family.samples)
    if (languageEntries.length === 0) throw new Error(`${label}.samples must not be empty`)
    const sampleIds = new Set()
    const familySamples = {}
    for (const [language, sampleId] of languageEntries) {
      if (!/^[a-z][a-z0-9-]*$/.test(language)) {
        throw new Error(`${label}.samples language keys must be lowercase slugs`)
      }
      assertNonEmptyString(sampleId, `${label}.samples.${language}`)
      if (!discoveredIds.has(sampleId)) {
        throw new Error(`${label}.samples.${language} references unknown sample: ${sampleId}`)
      }
      if (sampleIds.has(sampleId)) {
        throw new Error(`${label}.samples references the same sample more than once: ${sampleId}`)
      }
      sampleIds.add(sampleId)
      const sample = discoveredById.get(sampleId)
      if (sample.language !== language) {
        throw new Error(`${label}.samples.${language} references a ${sample.language} sample`)
      }
      familyPublishedIds.add(sampleId)
      familySamples[language] = sampleId
    }
    const familyLanguages = Object.keys(familySamples)

    let implementationSources
    if (family.implementationSources !== undefined) {
      assertObject(family.implementationSources, `${label}.implementationSources`)
      assertOnlyKeys(
        family.implementationSources,
        new Set(familyLanguages),
        `${label}.implementationSources`
      )
      implementationSources = {}
      for (const language of familyLanguages) {
        if (!Object.hasOwn(family.implementationSources, language)) {
          throw new Error(`${label}.implementationSources is missing mapped language: ${language}`)
        }
        const languageSources = family.implementationSources[language]
        const languageLabel = `${label}.implementationSources.${language}`
        assertObject(languageSources, languageLabel)
        assertOnlyKeys(languageSources, WORKSHOP_IMPLEMENTATION_SOURCE_KEYS, languageLabel)

        const variants = {}
        for (const variant of WORKSHOP_IMPLEMENTATION_SOURCE_KEYS) {
          if (!Object.hasOwn(languageSources, variant)) {
            throw new Error(`${languageLabel} is missing variant: ${variant}`)
          }
          const source = languageSources[variant]
          const sourceLabel = `${languageLabel}.${variant}`
          assertObject(source, sourceLabel)
          assertOnlyKeys(source, WORKSHOP_IMPLEMENTATION_VARIANT_KEYS, sourceLabel)
          const sourcePath = validateSafeRelativePath(source.path, `${sourceLabel}.path`)

          const sampleRoot = path.resolve(ROOT, familySamples[language])
          const sourceFile = path.resolve(sampleRoot, sourcePath)
          if (!sourceFile.startsWith(`${sampleRoot}${path.sep}`)) {
            throw new Error(`${sourceLabel}.path must stay within ${familySamples[language]}`)
          }
          if (!existsSync(sourceFile) || !statSync(sourceFile).isFile()) {
            throw new Error(
              `${sourceLabel}.path does not reference a file in ${familySamples[language]}: ${sourcePath}`
            )
          }
          variants[variant] = {
            path: sourcePath,
            region: validateWorkshopRegion(sourceFile, source.region, `${sourceLabel}.region`),
          }
        }
        if (variants.harness.region === variants.sdk.region && variants.harness.path === variants.sdk.path) {
          throw new Error(`${languageLabel} harness and sdk variants must reference distinct source regions`)
        }
        implementationSources[language] = variants
      }
    }

    if (!Array.isArray(family.lessons) || family.lessons.length === 0) {
      throw new Error(`${label}.lessons must be a non-empty array`)
    }
    const lessonIds = new Set()
    const lessons = family.lessons.map((lesson, index) => {
      const lessonLabel = `${label}.lessons[${index}]`
      assertObject(lesson, lessonLabel)
      assertOnlyKeys(lesson, WORKSHOP_LESSON_KEYS, lessonLabel)
      assertNonEmptyString(lesson.id, `${lessonLabel}.id`)
      if (!/^[a-z0-9][a-z0-9-]*$/.test(lesson.id)) {
        throw new Error(`${lessonLabel}.id must be a lowercase slug`)
      }
      if (lessonIds.has(lesson.id)) throw new Error(`${label}.lessons contains duplicate id: ${lesson.id}`)
      lessonIds.add(lesson.id)
      let sectionId = lesson.sectionId
      if (sectionId !== undefined) {
        assertNonEmptyString(sectionId, `${lessonLabel}.sectionId`)
        if (!/^[a-z0-9][a-z0-9-]*$/.test(sectionId)) {
          throw new Error(`${lessonLabel}.sectionId must be a lowercase slug`)
        }
      }
      if (lesson.section !== undefined) {
        assertNonEmptyString(lesson.section, `${lessonLabel}.section`)
      }
      if (sections.length > 0) {
        if (sectionId === undefined && lesson.section !== undefined) {
          sectionId = sectionTitles.get(lesson.section)
          if (sectionId === undefined) {
            throw new Error(`${lessonLabel}.section does not match a declared workshop section`)
          }
        }
        if (sectionId === undefined) {
          throw new Error(`${lessonLabel}.sectionId is required when family sections are declared`)
        }
        const section = sectionsById.get(sectionId)
        if (!section) {
          throw new Error(`${lessonLabel}.sectionId references unknown section: ${sectionId}`)
        }
        if (lesson.section !== undefined && lesson.section !== section.title) {
          throw new Error(`${lessonLabel}.section must match the title for sectionId ${sectionId}`)
        }
        if (section.status !== 'available') {
          throw new Error(`${lessonLabel}.sectionId must reference an available section`)
        }
      }
      assertNonEmptyString(lesson.title, `${lessonLabel}.title`)
      assertNonEmptyString(lesson.description, `${lessonLabel}.description`)
      assertNonEmptyString(lesson.story, `${lessonLabel}.story`)
      const concepts = validateStringArray(lesson.concepts, `${lessonLabel}.concepts`)
      assertNonEmptyString(lesson.walkthrough, `${lessonLabel}.walkthrough`)
      assertNonEmptyString(lesson.tryIt, `${lessonLabel}.tryIt`)
      assertNonEmptyString(lesson.challenge, `${lessonLabel}.challenge`)
      assertNonEmptyString(lesson.checkpoint, `${lessonLabel}.checkpoint`)
      assertNonEmptyString(lesson.implementation, `${lessonLabel}.implementation`)
      if (!WORKSHOP_IMPLEMENTATIONS.has(lesson.implementation)) {
        throw new Error(
          `${lessonLabel}.implementation must be assembly, sdk-extension, or application`
        )
      }
      assertObject(lesson.sources, `${lessonLabel}.sources`)
      assertOnlyKeys(lesson.sources, new Set(familyLanguages), `${lessonLabel}.sources`)

      const sources = {}
      for (const language of familyLanguages) {
        if (!Object.hasOwn(lesson.sources, language)) {
          throw new Error(`${lessonLabel}.sources is missing mapped language: ${language}`)
        }
        const source = lesson.sources[language]
        const sourceLabel = `${lessonLabel}.sources.${language}`
        assertObject(source, sourceLabel)
        assertOnlyKeys(source, new Set(['path', 'run']), sourceLabel)
        const sourcePath = validateSafeRelativePath(source.path, `${sourceLabel}.path`)
        assertNonEmptyString(source.run, `${sourceLabel}.run`)

        const sampleRoot = path.resolve(ROOT, familySamples[language])
        const sourceFile = path.resolve(sampleRoot, sourcePath)
        if (!sourceFile.startsWith(`${sampleRoot}${path.sep}`)) {
          throw new Error(`${sourceLabel}.path must stay within ${familySamples[language]}`)
        }
        if (!existsSync(sourceFile) || !statSync(sourceFile).isFile()) {
          throw new Error(`${sourceLabel}.path does not reference a file in ${familySamples[language]}: ${sourcePath}`)
        }
        sources[language] = {
          path: sourcePath,
          run: source.run,
        }
      }

      return {
        id: lesson.id,
        ...(sectionId ? { sectionId } : {}),
        ...(sectionsById.get(sectionId)?.title
          ? { section: sectionsById.get(sectionId).title }
          : lesson.section
            ? { section: lesson.section }
            : {}),
        title: lesson.title,
        description: lesson.description,
        story: lesson.story,
        concepts,
        walkthrough: lesson.walkthrough,
        tryIt: lesson.tryIt,
        challenge: lesson.challenge,
        checkpoint: lesson.checkpoint,
        implementation: lesson.implementation,
        sources,
      }
    })

    if (sections.length > 0) {
      let lastSectionOrder = -1
      for (const [lessonIndex, lesson] of lessons.entries()) {
        const sectionOrder = sectionOrderById.get(lesson.sectionId)
        if (sectionOrder < lastSectionOrder) {
          throw new Error(
            `${label}.lessons[${lessonIndex}].sectionId returns to an earlier section: ${lesson.sectionId}; lessons must follow declared section order`
          )
        }
        lastSectionOrder = sectionOrder
      }

      const lessonSectionIds = new Set(lessons.map((lesson) => lesson.sectionId).filter(Boolean))
      for (const section of sections) {
        if (section.status === 'available' && !lessonSectionIds.has(section.id)) {
          throw new Error(`${label}.sections available section has no lessons: ${section.id}`)
        }
      }
    }

    families[familyId] = {
      kind: family.kind,
      title: family.title,
      description: family.description,
      level: family.level,
      durationMinutes: family.durationMinutes,
      defaultImplementation: family.defaultImplementation,
      ...(implementationSources ? { implementationSources } : {}),
      ...(sections.length > 0 ? { sections } : {}),
      lessons,
      samples: familySamples,
    }
  }

  const metadataIds = new Set(Object.keys(catalog.samples))
  const unknownMetadataIds = [...metadataIds].filter((sampleId) => !discoveredIds.has(sampleId))
  if (unknownMetadataIds.length > 0) {
    throw new Error(`samples-catalog.json references unknown samples: ${unknownMetadataIds.join(', ')}`)
  }
  const unpublishedMetadataIds = [...metadataIds].filter(
    (sampleId) => !membership.has(sampleId) && !familyPublishedIds.has(sampleId)
  )
  if (unpublishedMetadataIds.length > 0) {
    throw new Error(
      `samples-catalog.json defines website metadata for unpublished samples: ${unpublishedMetadataIds.join(', ')}`
    )
  }
  const publishedIds = [...new Set([...membership.keys(), ...familyPublishedIds])]
  const missingMetadataIds = publishedIds.filter((sampleId) => !metadataIds.has(sampleId))
  if (missingMetadataIds.length > 0) {
    throw new Error(`samples-catalog.json is missing website metadata for: ${missingMetadataIds.join(', ')}`)
  }

  const metadata = new Map()
  for (const sampleId of publishedIds) {
    const sampleMetadata = catalog.samples[sampleId]
    const label = `samples-catalog.json.samples[${JSON.stringify(sampleId)}]`
    assertObject(sampleMetadata, label)
    assertOnlyKeys(sampleMetadata, SAMPLE_METADATA_KEYS, label)
    const editorial = {}
    if (sampleMetadata.title !== undefined) {
      assertNonEmptyString(sampleMetadata.title, `${sampleId}.title`)
      editorial.title = sampleMetadata.title
    }
    if (sampleMetadata.family !== undefined) {
      assertNonEmptyString(sampleMetadata.family, `${sampleId}.family`)
      if (!/^[a-z0-9][a-z0-9-]*$/.test(sampleMetadata.family)) {
        throw new Error(`${sampleId}.family must be a lowercase slug`)
      }
      editorial.family = sampleMetadata.family
    }
    if (sampleMetadata.docs === undefined) {
      throw new Error(`${sampleId} is published but has no documentation links`)
    }
    editorial.docs = validateDocs(sampleMetadata.docs, sampleId)
    metadata.set(sampleId, editorial)
  }

  for (const [familyId, family] of Object.entries(families)) {
    for (const sampleId of Object.values(family.samples)) {
      if (metadata.get(sampleId)?.family !== familyId) {
        throw new Error(`${sampleId} must declare family ${familyId}`)
      }
    }
  }

  const familyMembership = new Map()
  for (const [sampleId, editorial] of metadata) {
    if (!editorial.family) continue
    const collectionId = membership.get(sampleId)
    const language = discoveredById.get(sampleId).language
    const family = familyMembership.get(editorial.family)
    if (!family) {
      familyMembership.set(editorial.family, { collectionId, languages: new Set([language]) })
      continue
    }
    if (family.collectionId !== collectionId) {
      throw new Error(`family ${editorial.family} spans multiple website collections`)
    }
    if (family.languages.has(language)) {
      throw new Error(`family ${editorial.family} has more than one published ${language} sample`)
    }
    family.languages.add(language)
  }

  return { collections, families, metadata }
}

const catalog = readCatalog()
const { collections, families, metadata } = validateCatalog(catalog, baseSamples)
const samples = baseSamples.map((sample) => ({
  ...sample,
  slug: deriveSlug(sample),
  ...(metadata.get(sample.id) ?? {}),
}))

// Categories in numbered order, with friendly labels, for grouped rendering.
const categories = []
const seen = new Set()
for (const s of samples) {
  const key = `${s.language}/${s.category}`
  if (seen.has(key)) continue
  seen.add(key)
  categories.push({
    language: s.language,
    id: s.category,
    label: s.categoryLabel,
  })
}

function validateManifest() {
  const categoryKeys = new Set(categories.map((category) => `${category.language}/${category.id}`))
  const paths = new Set()
  const ids = new Set()
  const slugs = new Set()

  for (const sample of samples) {
    if (ids.has(sample.id)) throw new Error(`duplicate sample id: ${sample.id}`)
    ids.add(sample.id)
    if (!sample.title.trim()) throw new Error(`${sample.path} has no generated title`)
    if (!sample.description.trim()) {
      throw new Error(`${sample.path} has no description; add a README introduction or parent catalog entry`)
    }
    if (paths.has(sample.path)) throw new Error(`duplicate sample path: ${sample.path}`)
    paths.add(sample.path)

    const slug = sample.slug
    if (!/^[a-z0-9][a-z0-9/-]*$/.test(slug)) throw new Error(`${sample.path} generates an invalid slug: ${slug}`)
    if (slugs.has(slug)) throw new Error(`duplicate generated sample slug: ${slug}`)
    slugs.add(slug)

    const categoryKey = `${sample.language}/${sample.category}`
    if (!categoryKeys.has(categoryKey)) throw new Error(`${sample.path} references unknown category ${categoryKey}`)

    const sampleDir = path.join(ROOT, sample.path)
    if (!hasReadme(sampleDir) && !sample.notebook) {
      throw new Error(`${sample.path} has no root README.md or generated notebook guide`)
    }
    if (sample.notebook && !existsSync(path.join(sampleDir, sample.notebook))) {
      throw new Error(`${sample.path} references a missing notebook guide`)
    }
  }
}

validateManifest()

const manifestPath = path.join(ROOT, 'samples.json')
const manifest =
  JSON.stringify({ version: 1, catalog: 'curated', categories, collections, families, samples }, null, 2) + '\n'

if (process.argv.includes('--check')) {
  const current = existsSync(manifestPath) ? readFileSync(manifestPath, 'utf8') : ''
  if (current !== manifest) {
    console.error('samples.json is out of date; run node generate-samples-manifest.mjs')
    process.exitCode = 1
  } else {
    console.log(
      `samples.json is current — ${samples.length} samples, ${categories.length} categories, ${collections.length} collections, ${Object.keys(families).length} families`
    )
  }
} else {
  writeFileSync(manifestPath, manifest)
  console.log(
    `wrote samples.json — ${samples.length} samples, ${categories.length} categories, ${collections.length} collections, ${Object.keys(families).length} families`
  )
}
