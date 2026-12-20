# Generation and Design for Documentation and Site Plan

## Goal

Generate a documentation site for GitHub Pages featuring versioned / current documentation.
Tracked in [Issue #11](https://github.com/truthencode/grimblewyre-firetv/issues/11)
Simplify the base README.md and direct topics to website

## Notable features and technologies

* framework astro.build
  * [starlight-pydocs](https://ewels.github.io/starlight-pydocs/guides/getting-started/) for generating API docs
  * [versioned](https://ewels.github.io/starlight-pydocs/guides/versioned-docs/)
  * [code blocks](https://ewels.github.io/starlight-pydocs/guides/codeblocks/)


### Layout

- [ ] User Docs
    - [ ] Install
    - [ ] Simple Examples
- [ ] API Docs for the `grimblefyre-firetv` module (generated from tool)
- [ ] Developer Documents
    - [ ] How to:
        - [ ] Build
        - [ ] Test
        - [ ] Contribute
    - [ ] Plans - Include `Plan*.md` here
- [ ] Extensions


## Workflow
Build and publish on successful Release

### Questions
Should we produce a`mypkg.json` in the build workflow then [reference](https://ewels.github.io/starlight-pydocs/guides/getting-started/#without-python) it in this Doc Workflow vs rebuilding from `./src`? 
Version filters - any tagged release vs for example `non-dev`

    
