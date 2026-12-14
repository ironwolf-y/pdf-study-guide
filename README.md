# pdf-study-guide

A Claude Code skill that makes printable PDF study guides built on learning science: a pretest, a dated review schedule, questions in every section (mostly free recall), worked and faded examples, a mixed review, an answer key with explanations, and a one-page summary.

## Install

```
git clone https://github.com/ironwolf-y/pdf-study-guide ~/.claude/skills/pdf-study-guide
pip install reportlab pymupdf   # pymupdf is optional, used for page previews
```

Then ask Claude for a study guide ("make me a PDF study guide for my chem quiz on Friday").

## Use the builder directly

```
python scripts/build_guide.py example-spec.json out.pdf --preview out_png
```

See `spec-format.md` for the JSON format and `SKILL.md` for the content recipe.

## Research behind the skill

The content recipe comes from a review of learning-science research. Each design rule in `SKILL.md` maps to the work below.

### Retrieval practice (questions in every section, free recall over multiple choice)
- **Roediger, H. L., & Karpicke, J. D. (2006).** Test-enhanced learning: Taking memory tests improves long-term retention. *Psychological Science, 17*(3), 249–255. Self-testing beats rereading on delayed tests.
- **Rowland, C. A. (2014).** The effect of testing versus restudy on retention: A meta-analytic review of the testing effect. *Psychological Bulletin, 140*(6), 1432–1463. 61 studies; testing effect d ≈ 0.50, larger for recall tests than recognition tests. https://pubmed.ncbi.nlm.nih.gov/25150680/
- **Karpicke, J. D., & Roediger, H. L. (2008).** The critical importance of retrieval for learning. *Science, 319*(5865), 966–968. Basis for "re-test your misses".

### Feedback and the separate answer key
- **Butler, A. C., & Roediger, H. L. (2008).** Feedback enhances the positive effects and reduces the negative effects of multiple-choice testing. *Memory & Cognition, 36*(3), 604–616. https://pubmed.ncbi.nlm.nih.gov/18491500/
- **Butler, A. C., Karpicke, J. D., & Roediger, H. L. (2008).** Correcting a metacognitive error: Feedback increases retention of low-confidence correct responses. *JEP: Learning, Memory, and Cognition, 34*(4), 918–928. Basis for explanations in the answer key.
- Keeping answers in a separate key (not next to the question) is an inference from the recall-vs-recognition evidence, not a directly tested result.

### Pretesting
- **Richland, L. E., Kornell, N., & Kao, L. S. (2009).** The pretesting effect: Do unsuccessful retrieval attempts enhance learning? *JEP: Applied, 15*(3), 243–257.
- **Kornell, N., Hays, M. J., & Bjork, R. A. (2009).** Unsuccessful retrieval attempts enhance subsequent learning. *JEP: Learning, Memory, and Cognition, 35*(4), 989–998.

### Spacing and interleaving (the dated schedule and the mixed review)
- **Dunlosky, J., Rawson, K. A., Marsh, E. J., Nathan, M. J., & Willingham, D. T. (2013).** Improving students' learning with effective learning techniques. *Psychological Science in the Public Interest, 14*(1), 4–58. Practice testing and distributed practice rated high utility; rereading, highlighting and summarization rated low. This is the guide's core premise.
- **Cepeda, N. J., Vul, E., Rohrer, D., Wixted, J. T., & Pashler, H. (2008).** Spacing effects in learning: A temporal ridgeline of optimal retention. *Psychological Science, 19*(11), 1095–1102. Optimal review gaps scale with time until the test. https://pubmed.ncbi.nlm.nih.gov/19076480/
- **Rohrer, D., Dedrick, R. F., & Stershic, S. (2015).** Interleaved practice improves mathematics learning. *Journal of Educational Psychology, 107*(3), 900–908. Mixed practice beat blocked practice (d = 0.42 immediately, 0.79 delayed).

### Elaboration, examples and visuals ("why/how" questions, diagrams)
- **Dunlosky et al. (2013)**, above: elaborative interrogation and self-explanation rated moderate utility.
- **Chi, M. T. H., de Leeuw, N., Chiu, M.-H., & LaVancher, C. (1994).** Eliciting self-explanations improves understanding. *Cognitive Science, 18*(3), 439–477.
- **Weinstein, Y., Madan, C. R., & Sumeracki, M. A. (2018).** Teaching the science of learning. *Cognitive Research: Principles and Implications, 3*, 2. Concrete examples and dual coding.
- **Paivio, A. (1986).** *Mental Representations: A Dual Coding Approach.* Oxford University Press.
- **Mayer, R. E. (2009).** *Multimedia Learning* (2nd ed.). Cambridge University Press. Segmenting, signaling, redundancy and contiguity principles; avoid decorative "seductive details".

### Worked and faded examples
- **Renkl, A., Atkinson, R. K., Maier, U. H., & Staley, R. (2002).** From example study to problem solving: Smooth transitions help learning. *Journal of Experimental Education, 70*(4), 293–315.
- **Atkinson, R. K., Renkl, A., & Merrill, M. M. (2003).** Transitioning from studying examples to solving problems. *Journal of Educational Psychology, 95*(4), 774–783.
- **Kalyuga, S. (2007).** Expertise reversal effect and its implications for learner-tailored instruction. *Educational Psychology Review, 19*, 509–539.
- **Sweller, J.** — cognitive load theory (general basis for chunking and avoiding redundancy).

### Concept maps and cover-and-test tables
- **Nesbit, J. C., & Adesope, O. O. (2006).** Learning with concept and knowledge maps: A meta-analysis. *Review of Educational Research, 76*(3), 413–448.
- **Schroeder, N. L., Nesbit, J. C., Anguiano, C. J., & Adesope, O. O. (2018).** Studying and constructing concept maps: A meta-analysis. *Educational Psychology Review, 30*, 431–455.
- The Cornell-style cover-and-test column has thin direct evidence; it is included because it enables retrieval practice.

### Print layout and accessibility
- **Butterick, M.** *Practical Typography* — body size, line length, margins. https://practicaltypography.com/
- **W3C.** *PDF Techniques for WCAG 2.0* — contrast (4.5:1), bookmarks, document title and language. https://www.w3.org/TR/WCAG20-TECHS/PDF.html

### How these were checked
The research summary was compiled by AI research agents using web searches. Rowland (2014), Butler & Roediger (2008), Butler, Karpicke & Roediger (2008), Cepeda et al. (2008), Rohrer et al. (2015), Dunlosky et al. (2013), Renkl et al. (2002), Nesbit & Adesope (2006) and Schroeder et al. were confirmed against abstracts or publisher pages. The others are well-known works cited from background knowledge and were not re-checked; full citation details (pages, years) for those should be verified before academic reuse.
