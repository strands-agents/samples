# Contributing Guidelines

Thank you for your interest in contributing to our project. Whether it's a bug report, new feature, correction, or additional
documentation, we greatly value feedback and contributions from our community.

Please read through this document before submitting any issues or pull requests to ensure we have all the necessary
information to effectively respond to your bug report or contribution.


## Reporting Bugs/Feature Requests

We welcome you to use the GitHub issue tracker to report bugs or suggest features.

When filing an issue, please check existing open, or recently closed, issues to make sure somebody else hasn't already
reported the issue. Please try to include as much information as you can. Details like these are incredibly useful:

* A reproducible test case or series of steps
* The version of our code being used
* Any modifications you've made relevant to the bug
* Anything unusual about your environment or deployment


## Contributing via Pull Requests
Contributions via pull requests are much appreciated. Before sending us a pull request, please ensure that:

1. You are working against the latest source on the *main* branch.
2. You check existing open, and recently merged, pull requests to make sure someone else hasn't addressed the problem already.
3. You open an issue to discuss any significant work - we would hate for your time to be wasted.
4. For learning tutorials under `01-learn`, follow [the tutorial structure guide](.github/templates/01-tutorials/structure.md) and [README template](.github/templates/01-tutorials/readme.md). For use cases and other samples, follow [the use-case structure guide](.github/templates/use-cases/structure.md) and [README template](.github/templates/use-cases/readme.md).
5. To publish a complete website journey, add it to exactly one ordered collection in [`samples-catalog.json`](samples-catalog.json). Samples omitted from collections remain repository-only unless they belong to a top-level published family such as a cross-language workshop.
6. Add `docs` metadata for every published sample. Use a shared `family` when multiple languages implement one journey. Workshop families define their shared title, description, level, duration, ordered sections, lessons, and language-to-sample mapping in the top-level `families` object. Sections may be `available` or `planned`; only available sections contain published lessons. Each lesson includes its story, concepts, walkthrough, hands-on exercise, challenge, checkpoint, and per-language source mapping.
7. After adding, moving, or removing a sample, or changing metadata in `samples-catalog.json` or a catalog README, run `node generate-samples-manifest.mjs`. The documentation site reads the generated `samples.json` during its build and uses its generated `catalog: "curated"` marker to enable the curated catalog contract. A sample with multiple notebooks must include a root README that indexes them.
8. After changing the manifest generator, run `node --test generate-samples-manifest.test.mjs`.

To send us a pull request, please:

1. Fork the repository.
2. Modify the source; please focus on the specific change you are contributing. If you also reformat all the code, it will be hard for us to focus on your change.
3. Ensure local tests pass and run the code end-to-end using the language-specific commands documented by the sample.
4. Commit to your fork using clear commit messages.
5. Send us a pull request, answering any default questions in the pull request interface.
6. When opening a PR that fixes an issue, please include `Fixes #<issue-number>` in the PR description so GitHub automatically closes the issue on merge.
7. Pay attention to any automated CI failures reported in the pull request, and stay involved in the conversation.
8. Address any security scan findings reported in the PR. Review the scan results and resolve issues based on the feedback provided in PR comments.

## Extending a workshop

Treat each workshop as one application that grows through ordered sections, not
as a collection of unrelated snippets.

1. Add a future track to the workshop family's `sections` array with
   `status: "planned"`, an outcome, a level, an estimated duration, and the
   topics it is expected to cover. Planned sections appear on the workshop
   roadmap but do not create lesson pages or sidebar links.
2. Build and test the lesson in every language listed by the workshop family.
   Keep the customer scenario, checkpoint, and application contract aligned
   even when the language-specific implementation differs.
3. Add the lesson metadata and a source mapping for every supported language.
   Include the story beat, concepts, walkthrough, hands-on exercise, observable
   result or offline checkpoint, and a small challenge.
4. Change the section to `status: "available"` only after all of its lessons
   are runnable and the language implementations have reached parity.
5. Regenerate `samples.json`, run the manifest tests, and run each
   language-specific workshop test suite before opening the pull request.

This flow lets the public roadmap describe production, deployment, and
advanced tracks without publishing incomplete tutorials.


GitHub provides additional document on [forking a repository](https://help.github.com/articles/fork-a-repo/) and
[creating a pull request](https://help.github.com/articles/creating-a-pull-request/).


## Finding contributions to work on
Looking at the existing issues is a great way to find something to contribute on. As our projects, by default, use the default GitHub issue labels (enhancement/bug/duplicate/help wanted/invalid/question/wontfix), looking at any 'help wanted' issues is a great place to start.


## Code of Conduct
This project has adopted the [Amazon Open Source Code of Conduct](https://aws.github.io/code-of-conduct).
For more information see the [Code of Conduct FAQ](https://aws.github.io/code-of-conduct-faq) or contact
opensource-codeofconduct@amazon.com with any additional questions or comments.


## Security issue notifications
If you discover a potential security issue in this project we ask that you notify AWS/Amazon Security via our [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Please do **not** create a public github issue.


## Licensing

See the [LICENSE](LICENSE) file for our project's licensing. We will ask you to confirm the licensing of your contribution.
