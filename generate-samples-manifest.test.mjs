import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtemp, mkdir, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

const GENERATOR = fileURLToPath(new URL('./generate-samples-manifest.mjs', import.meta.url))
const REPOSITORY_ROOT = path.dirname(GENERATOR)
const SAMPLE_ID = 'python/01-learn/01-example'
const DOCS = [{ label: 'Documentation', url: 'https://example.com/docs' }]
const LESSON_NARRATIVE = {
  story: 'Riley needs a trustworthy answer before the support journey can continue.',
  concepts: ['System prompts', 'Deterministic boundaries'],
  walkthrough: 'Configure the agent, run one support turn, and inspect the result.',
  tryIt: 'Run the lesson with ORD-123 and observe the stable support fields.',
  challenge: 'Change the customer prompt while preserving the same support boundary.',
}

test('workshop Docker contexts exclude local credentials', async () => {
  const ignores = [
    'python/01-learn/21-agent-application/.dockerignore',
    'typescript/01-learn/08-agent-application/.dockerignore',
    'rust/01-learn/01-agent-application/.dockerignore',
  ]

  for (const relativePath of ignores) {
    const contents = await readFile(path.join(REPOSITORY_ROOT, relativePath), 'utf8')
    for (const pattern of ['.env', '.env.*', '*.pem', '*.key']) {
      assert.match(contents, new RegExp(`^${pattern.replaceAll('.', '\\.').replaceAll('*', '.*')}$`, 'm'))
    }
  }
})

async function writeCatalog(root, { samples = {}, collections = [], families = {} }) {
  await writeFile(
    path.join(root, 'samples-catalog.json'),
    `${JSON.stringify({ version: 1, collections, families, samples }, null, 2)}\n`
  )
}

async function addSample(root, sampleId, title = 'Variant') {
  const sampleDir = path.join(root, sampleId)
  await mkdir(sampleDir, { recursive: true })
  await writeFile(path.join(sampleDir, 'README.md'), `# ${title}\n\nA complete sample.\n`)
}

async function addSource(root, sampleId, sourcePath) {
  const sourceFile = path.join(root, sampleId, sourcePath)
  await mkdir(path.dirname(sourceFile), { recursive: true })
  await writeFile(sourceFile, '// workshop source\n')
}

async function writeWorkshopCatalog(root, family) {
  await writeCatalog(root, {
    families: { 'agent-application': family },
    samples: {
      [SAMPLE_ID]: {
        family: 'agent-application',
        docs: DOCS,
      },
    },
  })
}

async function createFixture(
  t,
  { description, notebooks = [], readme = true, metadata, collections = [], families = {} }
) {
  const root = await mkdtemp(path.join(tmpdir(), 'samples-manifest-'))
  t.after(() => rm(root, { recursive: true, force: true }))

  const categoryDir = path.join(root, 'python', '01-learn')
  const sampleDir = path.join(categoryDir, '01-example')
  await mkdir(sampleDir, { recursive: true })
  await mkdir(path.join(root, 'typescript'), { recursive: true })

  await writeFile(
    path.join(categoryDir, 'README.md'),
    `# Learn\n\n| Sample | Description |\n| --- | --- |\n| [Example](./01-example/) | ${description} |\n`
  )
  if (readme) {
    await writeFile(path.join(sampleDir, 'README.md'), '# Example\n\nFallback description.\n')
  }
  for (const notebook of notebooks) {
    await writeFile(path.join(sampleDir, notebook), '{}\n')
  }
  await writeCatalog(root, {
    samples: metadata ? { [SAMPLE_ID]: metadata } : {},
    collections,
    families,
  })

  return root
}

function runGenerator(root, ...args) {
  return spawnSync(process.execPath, [GENERATOR, ...args], {
    cwd: root,
    encoding: 'utf8',
  })
}

test('preserves inline code while cleaning Markdown and HTML', async (t) => {
  const root = await createFixture(t, {
    description:
      'Use `foo_bar` in `<workspace>`; calculate `a*b`; read [docs](https://example.com); keep **bold**, _emphasis_, and <strong>HTML</strong>.',
  })

  const result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)

  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  assert.equal(manifest.catalog, 'curated')
  assert.deepEqual(manifest.families, {})
  assert.equal(
    manifest.samples[0].description,
    'Use foo_bar in <workspace>; calculate a*b; read docs; keep bold, emphasis, and HTML.'
  )
  assert.equal(manifest.samples[0].slug, 'python/example')
  assert.equal('placement' in manifest.samples[0], false)
  assert.equal('kind' in manifest.samples[0], false)
})

test('truncates descriptions at a word boundary', async (t) => {
  const root = await createFixture(t, {
    description: Array.from({ length: 80 }, (_, index) => `word${index}`).join(' '),
  })

  const result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)

  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  const description = manifest.samples[0].description
  assert.ok(description.length <= 240)
  assert.match(description, /…$/)
  assert.doesNotMatch(description, /\s…$/)
})

test('rejects multiple notebooks without a root README', async (t) => {
  const root = await createFixture(t, {
    description: 'A multi-part notebook sample',
    notebooks: ['01-introduction.ipynb', '02-advanced.ipynb'],
    readme: false,
  })

  const result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /python\/01-learn\/01-example/)
  assert.match(result.stderr, /multiple notebooks but no root README\.md to index them/)
  await assert.rejects(readFile(path.join(root, 'samples.json'), 'utf8'), { code: 'ENOENT' })
})

test('allows nested notebooks folded into a README-bearing sample', async (t) => {
  const root = await createFixture(t, {
    description: 'A sample with supporting notebooks',
  })
  const notebooksDir = path.join(root, 'python', '01-learn', '01-example', 'notebooks')
  await mkdir(notebooksDir)
  await writeFile(path.join(notebooksDir, '01-introduction.ipynb'), '{}\n')
  await writeFile(path.join(notebooksDir, '02-advanced.ipynb'), '{}\n')

  const result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)

  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  assert.deepEqual(
    manifest.samples.map((sample) => sample.path),
    [SAMPLE_ID]
  )
})

test('merges ordered collections and website metadata', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete application',
    metadata: {
      title: 'Build a Complete Example',
      family: 'example-family',
      docs: [{ label: 'Tools', url: 'https://example.com/docs/tools' }],
    },
    collections: [
      {
        id: 'learn',
        label: 'Learn',
        description: 'Complete applications',
        samples: [SAMPLE_ID],
      },
    ],
  })

  const result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)

  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  assert.deepEqual(manifest.collections, [
    {
      id: 'learn',
      label: 'Learn',
      description: 'Complete applications',
      samples: [SAMPLE_ID],
    },
  ])
  assert.deepEqual(
    {
      title: manifest.samples[0].title,
      family: manifest.samples[0].family,
      docs: manifest.samples[0].docs,
    },
    {
      title: 'Build a Complete Example',
      family: 'example-family',
      docs: [{ label: 'Tools', url: 'https://example.com/docs/tools' }],
    }
  )
})

test('publishes an ordered cross-language workshop family outside collections', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete Python workshop',
  })
  const typescriptId = 'typescript/01-learn/01-example'
  await addSample(root, typescriptId, 'TypeScript Workshop')
  await addSource(root, SAMPLE_ID, '01_first_agent.py')
  await addSource(root, SAMPLE_ID, '02_add_a_tool.py')
  await addSource(root, typescriptId, 'src/01_first_agent.ts')
  await addSource(root, typescriptId, 'src/02_add_a_tool.ts')
  await writeCatalog(root, {
    families: {
      'agent-application': {
        kind: 'workshop',
        title: 'Build an Agent Application',
        description: 'Build the same agent in multiple languages.',
        level: 'beginner',
        durationMinutes: 60,
        defaultImplementation: 'harness',
        sections: [
          {
            id: 'agent-fundamentals',
            title: 'Agent fundamentals',
            description: 'Ground the support agent in tools, schemas, and tests.',
            outcome: 'A tested support agent with deterministic business logic.',
            level: 'beginner',
            durationMinutes: 30,
            status: 'available',
            topics: ['Tools', 'Testing'],
          },
          {
            id: 'build-the-application',
            title: 'Build the application',
            description: 'Turn the agent into an interactive application.',
            outcome: 'A browser application backed by the support agent.',
            level: 'beginner',
            durationMinutes: 30,
            status: 'available',
          },
          {
            id: 'deploy-and-operate',
            title: 'Deploy and operate',
            description: 'Prepare the application for a managed runtime.',
            outcome: 'A production deployment with operational controls.',
            level: 'intermediate',
            durationMinutes: 60,
            status: 'planned',
          },
        ],
        lessons: [
          {
            id: 'first-agent',
            sectionId: 'agent-fundamentals',
            title: 'Create your first agent',
            description: 'Configure and invoke a minimal agent.',
            ...LESSON_NARRATIVE,
            checkpoint: 'The agent responds using its system prompt.',
            implementation: 'assembly',
            sources: {
              python: {
                path: '01_first_agent.py',
                run: 'python 01_first_agent.py',
              },
              typescript: {
                path: 'src/01_first_agent.ts',
                run: 'npm run lesson:1',
              },
            },
          },
          {
            id: 'add-a-tool',
            sectionId: 'build-the-application',
            title: 'Add a tool',
            description: 'Give the agent a deterministic capability.',
            ...LESSON_NARRATIVE,
            checkpoint: 'The agent uses the deterministic tool.',
            implementation: 'assembly',
            sources: {
              python: {
                path: '02_add_a_tool.py',
                run: 'python 02_add_a_tool.py',
              },
              typescript: {
                path: 'src/02_add_a_tool.ts',
                run: 'npm run lesson:2',
              },
            },
          },
        ],
        samples: {
          python: SAMPLE_ID,
          typescript: typescriptId,
        },
      },
    },
    samples: {
      [SAMPLE_ID]: {
        family: 'agent-application',
        docs: DOCS,
      },
      [typescriptId]: {
        family: 'agent-application',
        docs: DOCS,
      },
    },
  })

  const result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)

  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  assert.deepEqual(manifest.collections, [])
  assert.deepEqual(manifest.families, {
    'agent-application': {
      kind: 'workshop',
      title: 'Build an Agent Application',
      description: 'Build the same agent in multiple languages.',
      level: 'beginner',
      durationMinutes: 60,
      defaultImplementation: 'harness',
      sections: [
        {
          id: 'agent-fundamentals',
          title: 'Agent fundamentals',
          description: 'Ground the support agent in tools, schemas, and tests.',
          outcome: 'A tested support agent with deterministic business logic.',
          level: 'beginner',
          durationMinutes: 30,
          status: 'available',
          topics: ['Tools', 'Testing'],
        },
        {
          id: 'build-the-application',
          title: 'Build the application',
          description: 'Turn the agent into an interactive application.',
          outcome: 'A browser application backed by the support agent.',
          level: 'beginner',
          durationMinutes: 30,
          status: 'available',
        },
        {
          id: 'deploy-and-operate',
          title: 'Deploy and operate',
          description: 'Prepare the application for a managed runtime.',
          outcome: 'A production deployment with operational controls.',
          level: 'intermediate',
          durationMinutes: 60,
          status: 'planned',
        },
      ],
      lessons: [
        {
          id: 'first-agent',
          sectionId: 'agent-fundamentals',
          section: 'Agent fundamentals',
          title: 'Create your first agent',
          description: 'Configure and invoke a minimal agent.',
          ...LESSON_NARRATIVE,
          checkpoint: 'The agent responds using its system prompt.',
          implementation: 'assembly',
          sources: {
            python: {
              path: '01_first_agent.py',
              run: 'python 01_first_agent.py',
            },
            typescript: {
              path: 'src/01_first_agent.ts',
              run: 'npm run lesson:1',
            },
          },
        },
        {
          id: 'add-a-tool',
          sectionId: 'build-the-application',
          section: 'Build the application',
          title: 'Add a tool',
          description: 'Give the agent a deterministic capability.',
          ...LESSON_NARRATIVE,
          checkpoint: 'The agent uses the deterministic tool.',
          implementation: 'assembly',
          sources: {
            python: {
              path: '02_add_a_tool.py',
              run: 'python 02_add_a_tool.py',
            },
            typescript: {
              path: 'src/02_add_a_tool.ts',
              run: 'npm run lesson:2',
            },
          },
        },
      ],
      samples: {
        python: SAMPLE_ID,
        typescript: typescriptId,
      },
    },
  })
  assert.deepEqual(
    manifest.samples
      .filter((sample) => sample.family === 'agent-application')
      .map((sample) => [sample.language, sample.id]),
    [
      ['python', SAMPLE_ID],
      ['typescript', typescriptId],
    ]
  )
})

test('validates workshop family language mappings and sample metadata', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete workshop',
  })
  const family = {
    kind: 'workshop',
    title: 'Build an Agent Application',
    description: 'Build an agent.',
    level: 'beginner',
    durationMinutes: 60,
    defaultImplementation: 'harness',
    lessons: [
      {
        id: 'first-agent',
        title: 'Create your first agent',
        description: 'Configure and invoke a minimal agent.',
        ...LESSON_NARRATIVE,
        checkpoint: 'The agent responds using its system prompt.',
        implementation: 'assembly',
        sources: {
          typescript: {
            path: 'src/01_first_agent.ts',
            run: 'npm run lesson:1',
          },
        },
      },
    ],
    samples: { typescript: SAMPLE_ID },
  }

  await writeCatalog(root, {
    families: { 'agent-application': family },
    samples: {
      [SAMPLE_ID]: {
        family: 'agent-application',
        docs: DOCS,
      },
    },
  })
  let result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /references a python sample/)

  family.samples = { python: SAMPLE_ID }
  family.lessons[0].sources = {
    python: {
      path: '01_first_agent.py',
      run: 'python 01_first_agent.py',
    },
  }
  await addSource(root, SAMPLE_ID, '01_first_agent.py')
  await writeCatalog(root, {
    families: { 'agent-application': family },
    samples: {
      [SAMPLE_ID]: {
        family: 'different-family',
        docs: DOCS,
      },
    },
  })
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /must declare family agent-application/)
})

test('publishes validated workshop implementation source regions', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete workshop',
  })
  await addSource(root, SAMPLE_ID, '01_first_agent.py')
  await writeFile(
    path.join(root, SAMPLE_ID, 'agent_factory.py'),
    [
      'def build_agent():',
      '    # workshop-region harness-assembly:start',
      '    return create_harness()',
      '    # workshop-region harness-assembly:end',
      '',
      '# workshop-region sdk-assembly:start',
      'agent = Agent()',
      '# workshop-region sdk-assembly:end',
      '',
    ].join('\n')
  )
  const family = {
    kind: 'workshop',
    title: 'Build an Agent Application',
    description: 'Build an agent.',
    level: 'beginner',
    durationMinutes: 60,
    defaultImplementation: 'harness',
    implementationSources: {
      python: {
        harness: {
          path: 'agent_factory.py',
          region: 'harness-assembly',
        },
        sdk: {
          path: 'agent_factory.py',
          region: 'sdk-assembly',
        },
      },
    },
    lessons: [
      {
        id: 'first-agent',
        title: 'Create your first agent',
        description: 'Configure and invoke a minimal agent.',
        ...LESSON_NARRATIVE,
        checkpoint: 'The agent responds using its system prompt.',
        implementation: 'assembly',
        sources: {
          python: {
            path: '01_first_agent.py',
            run: 'python 01_first_agent.py',
          },
        },
      },
    ],
    samples: { python: SAMPLE_ID },
  }

  await writeWorkshopCatalog(root, family)
  let result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)
  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  assert.deepEqual(manifest.families['agent-application'].implementationSources, family.implementationSources)

  family.implementationSources.python.sdk.region = 'missing-region'
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /exactly one workshop-region missing-region:start/)
})

test('rejects unsupported family kinds', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete workshop',
  })

  await writeCatalog(root, {
    families: {
      'agent-application': {
        kind: 'tutorial',
        title: 'Build an Agent Application',
        description: 'Build an agent.',
        level: 'beginner',
        durationMinutes: 60,
        defaultImplementation: 'harness',
        lessons: [
          {
            id: 'first-agent',
            title: 'Create your first agent',
            description: 'Configure and invoke a minimal agent.',
            ...LESSON_NARRATIVE,
            checkpoint: 'The agent responds using its system prompt.',
            implementation: 'assembly',
            sources: {
              python: {
                path: '01_first_agent.py',
                run: 'python 01_first_agent.py',
              },
            },
          },
        ],
        samples: { python: SAMPLE_ID },
      },
    },
    samples: {
      [SAMPLE_ID]: {
        family: 'agent-application',
        docs: DOCS,
      },
    },
  })

  const result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /kind must be "workshop"/)
})

test('requires lesson checkpoints and sources for every mapped language', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete workshop',
  })
  await addSource(root, SAMPLE_ID, '01_first_agent.py')
  const lesson = {
    id: 'first-agent',
    title: 'Create your first agent',
    description: 'Configure and invoke a minimal agent.',
    ...LESSON_NARRATIVE,
    checkpoint: ' ',
    implementation: 'assembly',
    sources: {
      python: {
        path: '01_first_agent.py',
        run: 'python 01_first_agent.py',
      },
    },
  }
  const family = {
    kind: 'workshop',
    title: 'Build an Agent Application',
    description: 'Build an agent.',
    level: 'beginner',
    durationMinutes: 60,
    defaultImplementation: 'harness',
    lessons: [lesson],
    samples: { python: SAMPLE_ID },
  }

  await writeWorkshopCatalog(root, family)
  let result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.checkpoint must be a non-empty string/)

  lesson.checkpoint = 'The agent responds using its system prompt.'
  lesson.sources = {}
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.sources is missing mapped language: python/)

  lesson.sources = {
    python: {
      path: '01_first_agent.py',
      run: 'python 01_first_agent.py',
    },
    typescript: {
      path: 'src/01_first_agent.ts',
      run: 'npm run lesson:1',
    },
  }
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.sources has unsupported field: typescript/)
})

test('validates optional lesson section metadata', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete workshop',
  })
  await addSource(root, SAMPLE_ID, '01_first_agent.py')
  const family = {
    kind: 'workshop',
    title: 'Build an Agent Application',
    description: 'Build an agent and turn it into an application.',
    level: 'beginner',
    durationMinutes: 120,
    defaultImplementation: 'harness',
    lessons: [
      {
        id: 'first-agent',
        section: ' ',
        title: 'Create your first agent',
        description: 'Configure and invoke a minimal agent.',
        ...LESSON_NARRATIVE,
        checkpoint: 'The agent responds using its system prompt.',
        implementation: 'assembly',
        sources: {
          python: {
            path: '01_first_agent.py',
            run: 'python 01_first_agent.py',
          },
        },
      },
    ],
    samples: { python: SAMPLE_ID },
  }

  await writeWorkshopCatalog(root, family)
  let result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.section must be a non-empty string/)

  family.lessons[0].section = 'Agent fundamentals'
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)

  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  assert.equal(manifest.families['agent-application'].lessons[0].section, 'Agent fundamentals')
})

test('publishes durable workshop sections and resolves section ids', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete workshop',
  })
  await addSource(root, SAMPLE_ID, '01_first_agent.py')
  const lesson = {
    id: 'first-agent',
    sectionId: 'agent-fundamentals',
    title: 'Create your first agent',
    description: 'Configure and invoke a minimal agent.',
    ...LESSON_NARRATIVE,
    checkpoint: 'The agent responds using its system prompt.',
    implementation: 'assembly',
    sources: {
      python: {
        path: '01_first_agent.py',
        run: 'python 01_first_agent.py',
      },
    },
  }
  const family = {
    kind: 'workshop',
    title: 'Build an Agent Application',
    description: 'Build an agent and turn it into an application.',
    level: 'beginner',
    durationMinutes: 120,
    defaultImplementation: 'harness',
    sections: [
      {
        id: 'agent-fundamentals',
        title: 'Agent fundamentals',
        description: 'Ground the agent in trusted data and tests.',
        outcome: 'A tested support agent.',
        level: 'beginner',
        durationMinutes: 45,
        status: 'available',
        topics: ['Tools', 'Testing'],
      },
      {
        id: 'deploy-and-operate',
        title: 'Deploy and operate',
        description: 'Prepare the application for a managed runtime.',
        outcome: 'A production deployment with operational controls.',
        level: 'intermediate',
        durationMinutes: 90,
        status: 'planned',
      },
    ],
    lessons: [lesson],
    samples: { python: SAMPLE_ID },
  }

  await writeWorkshopCatalog(root, family)
  let result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)

  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  const workshop = manifest.families['agent-application']
  assert.equal(workshop.sections[0].status, 'available')
  assert.deepEqual(workshop.sections[0].topics, ['Tools', 'Testing'])
  assert.equal(workshop.sections[1].status, 'planned')
  assert.equal(workshop.lessons[0].sectionId, 'agent-fundamentals')
  assert.equal(workshop.lessons[0].section, 'Agent fundamentals')

  delete lesson.sectionId
  lesson.section = 'Agent fundamentals'
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)
  const legacyManifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  assert.equal(legacyManifest.families['agent-application'].lessons[0].sectionId, 'agent-fundamentals')

  delete lesson.section
  lesson.sectionId = 'missing-section'
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.sectionId references unknown section: missing-section/)

  lesson.sectionId = 'deploy-and-operate'
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.sectionId must reference an available section/)

  lesson.sectionId = 'agent-fundamentals'
  family.sections[1].status = 'soon'
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.status must be available or planned/)
})

test('requires available workshop sections to be complete and ordered', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete workshop',
  })
  await addSource(root, SAMPLE_ID, '01_first_agent.py')
  await addSource(root, SAMPLE_ID, '02_add_a_tool.py')
  await addSource(root, SAMPLE_ID, '03_structured_output.py')

  const lesson = (id, sourcePath, section) => ({
    id,
    ...section,
    title: id,
    description: `Complete the ${id} lesson.`,
    ...LESSON_NARRATIVE,
    checkpoint: `The ${id} checkpoint passes.`,
    implementation: 'assembly',
    sources: {
      python: {
        path: sourcePath,
        run: `python ${sourcePath}`,
      },
    },
  })
  const firstLesson = lesson('first-agent', '01_first_agent.py', {
    section: 'Agent fundamentals',
  })
  const secondLesson = lesson('add-a-tool', '02_add_a_tool.py', {
    sectionId: 'build-the-application',
  })
  const thirdLesson = lesson('structured-output', '03_structured_output.py', {
    sectionId: 'build-the-application',
  })
  const family = {
    kind: 'workshop',
    title: 'Build an Agent Application',
    description: 'Build an agent and turn it into an application.',
    level: 'beginner',
    durationMinutes: 120,
    defaultImplementation: 'harness',
    sections: [
      {
        id: 'agent-fundamentals',
        title: 'Agent fundamentals',
        description: 'Ground the agent in trusted data and tests.',
        outcome: 'A tested support agent.',
        level: 'beginner',
        durationMinutes: 45,
        status: 'available',
      },
      {
        id: 'build-the-application',
        title: 'Build the application',
        description: 'Turn the agent into an interactive application.',
        outcome: 'A local support application.',
        level: 'beginner',
        durationMinutes: 75,
        status: 'available',
      },
      {
        id: 'deploy-and-operate',
        title: 'Deploy and operate',
        description: 'Prepare the application for deployment.',
        outcome: 'A portable deployment workflow.',
        level: 'intermediate',
        durationMinutes: 90,
        status: 'planned',
      },
    ],
    lessons: [firstLesson, secondLesson, thirdLesson],
    samples: { python: SAMPLE_ID },
  }

  await writeWorkshopCatalog(root, family)
  let result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)
  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  assert.equal(manifest.families['agent-application'].lessons[0].sectionId, 'agent-fundamentals')

  family.lessons = [secondLesson, firstLesson, thirdLesson]
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /sectionId returns to an earlier section: agent-fundamentals/)
  assert.match(result.stderr, /lessons must follow declared section order/)

  family.lessons = [firstLesson]
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /available section has no lessons: build-the-application/)
})

test('requires complete lesson narrative metadata', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete workshop',
  })
  await addSource(root, SAMPLE_ID, '01_first_agent.py')
  const lesson = {
    id: 'first-agent',
    title: 'Create your first agent',
    description: 'Configure and invoke a minimal agent.',
    ...LESSON_NARRATIVE,
    checkpoint: 'The agent responds using its system prompt.',
    implementation: 'assembly',
    sources: {
      python: {
        path: '01_first_agent.py',
        run: 'python 01_first_agent.py',
      },
    },
  }
  const family = {
    kind: 'workshop',
    title: 'Build an Agent Application',
    description: 'Build an agent.',
    level: 'beginner',
    durationMinutes: 60,
    defaultImplementation: 'harness',
    lessons: [lesson],
    samples: { python: SAMPLE_ID },
  }

  lesson.story = ' '
  await writeWorkshopCatalog(root, family)
  let result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.story must be a non-empty string/)

  lesson.story = LESSON_NARRATIVE.story
  lesson.concepts = []
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.concepts must be a non-empty array/)

  lesson.concepts = LESSON_NARRATIVE.concepts
  lesson.walkthrough = ''
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.walkthrough must be a non-empty string/)
})

test('validates strict, safe, existing lesson source metadata', async (t) => {
  const root = await createFixture(t, {
    description: 'A complete workshop',
  })
  await addSource(root, SAMPLE_ID, '01_first_agent.py')
  const source = {
    path: '01_first_agent.py',
    run: 'python 01_first_agent.py',
    note: 'Not part of the source contract',
  }
  const family = {
    kind: 'workshop',
    title: 'Build an Agent Application',
    description: 'Build an agent.',
    level: 'beginner',
    durationMinutes: 60,
    defaultImplementation: 'harness',
    lessons: [
      {
        id: 'first-agent',
        title: 'Create your first agent',
        description: 'Configure and invoke a minimal agent.',
        ...LESSON_NARRATIVE,
        checkpoint: 'The agent responds using its system prompt.',
        implementation: 'assembly',
        sources: { python: source },
      },
    ],
    samples: { python: SAMPLE_ID },
  }

  await writeWorkshopCatalog(root, family)
  let result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.sources\.python has unsupported field: note/)

  delete source.note
  source.path = '../outside.py'
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.path must be a safe relative path using forward slashes/)

  source.path = 'missing.py'
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.path does not reference a file/)

  source.path = '01_first_agent.py'
  source.run = ' '
  await writeWorkshopCatalog(root, family)
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /\.run must be a non-empty string/)
})

test('treats samples omitted from collections as unpublished', async (t) => {
  const root = await createFixture(t, { description: 'First sample' })
  const unpublishedId = 'python/01-learn/02-unpublished'
  await addSample(root, unpublishedId, 'Unpublished')

  const result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)

  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  assert.deepEqual(manifest.collections, [])
  assert.deepEqual(
    manifest.samples.map((sample) => sample.id),
    [SAMPLE_ID, unpublishedId]
  )
  assert.equal('repositoryOnly' in manifest, false)
})

test('requires published samples to belong to exactly one collection', async (t) => {
  const root = await createFixture(t, {
    description: 'Published application',
    metadata: { docs: DOCS },
    collections: [
      { id: 'learn', label: 'Learn', samples: [SAMPLE_ID] },
      { id: 'deploy', label: 'Deploy', samples: [SAMPLE_ID] },
    ],
  })

  const result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /belongs to more than one website collection/)
})

test('requires documentation links for published samples', async (t) => {
  const root = await createFixture(t, {
    description: 'Published application',
    collections: [{ id: 'learn', label: 'Learn', samples: [SAMPLE_ID] }],
  })

  let result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /missing website metadata/)

  await writeCatalog(root, {
    collections: [{ id: 'learn', label: 'Learn', samples: [SAMPLE_ID] }],
    samples: { [SAMPLE_ID]: {} },
  })
  result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /published but has no documentation links/)
})

test('requires non-empty editorial titles', async (t) => {
  const root = await createFixture(t, {
    description: 'Published application',
    metadata: { title: ' ', docs: DOCS },
    collections: [{ id: 'learn', label: 'Learn', samples: [SAMPLE_ID] }],
  })

  const result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /title must be a non-empty string/)
})

test('requires secure documentation links', async (t) => {
  const root = await createFixture(t, {
    description: 'Application documentation',
    metadata: {
      docs: [{ label: 'Documentation', url: 'http://example.com/docs' }],
    },
    collections: [{ id: 'learn', label: 'Learn', samples: [SAMPLE_ID] }],
  })

  const result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /docs\[0\]\.url must use https/)
})

test('rejects catalog references that do not match published samples', async (t) => {
  const root = await createFixture(t, { description: 'A complete application' })
  const unknownId = 'python/01-learn/02-missing'
  const cases = [
    {
      catalog: {
        collections: [{ id: 'learn', label: 'Learn', samples: [unknownId] }],
      },
      message: /collection.*references unknown sample/i,
    },
    {
      catalog: { samples: { [unknownId]: { docs: DOCS } } },
      message: /references unknown samples/,
    },
    {
      catalog: { samples: { [SAMPLE_ID]: { docs: DOCS } } },
      message: /website metadata for unpublished samples/,
    },
  ]

  for (const { catalog, message } of cases) {
    await writeCatalog(root, catalog)
    const result = runGenerator(root)
    assert.notEqual(result.status, 0)
    assert.match(result.stderr, message)
  }
})

test('discovers documented migration samples outside numbered categories', async (t) => {
  const root = await createFixture(t, { description: 'A concept sample' })
  const migrationId = 'python/migration/langgraph'
  await addSample(root, migrationId, 'LangGraph Migration')

  const result = runGenerator(root)
  assert.equal(result.status, 0, result.stderr)

  const manifest = JSON.parse(await readFile(path.join(root, 'samples.json'), 'utf8'))
  const migration = manifest.samples.find((sample) => sample.id === migrationId)
  assert.equal(migration.category, 'migration')
  assert.equal(migration.categoryLabel, 'Migration')
  assert.equal(migration.slug, 'python/migration/langgraph')
})

test('rejects multiple published samples for one family and language', async (t) => {
  const root = await createFixture(t, { description: 'A complete application' })
  const secondId = 'python/01-learn/02-variant'
  await addSample(root, secondId)
  await writeCatalog(root, {
    collections: [{ id: 'learn', label: 'Learn', samples: [SAMPLE_ID, secondId] }],
    samples: {
      [SAMPLE_ID]: { family: 'example-family', docs: DOCS },
      [secondId]: { family: 'example-family', docs: DOCS },
    },
  })

  const result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /family example-family has more than one published python sample/)
})

test('requires a family to stay within one website collection', async (t) => {
  const root = await createFixture(t, { description: 'A complete application' })
  const typescriptId = 'typescript/01-learn/01-variant'
  await addSample(root, typescriptId)
  await writeCatalog(root, {
    collections: [
      { id: 'learn', label: 'Learn', samples: [SAMPLE_ID] },
      { id: 'deploy', label: 'Deploy', samples: [typescriptId] },
    ],
    samples: {
      [SAMPLE_ID]: { family: 'example-family', docs: DOCS },
      [typescriptId]: { family: 'example-family', docs: DOCS },
    },
  })

  const result = runGenerator(root)
  assert.notEqual(result.status, 0)
  assert.match(result.stderr, /family example-family spans multiple website collections/)
})
