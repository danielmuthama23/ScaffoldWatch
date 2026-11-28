"""Narration. Each beat = (reveal step, caption text, spoken text if pronunciation needs help)."""

SCENES = [
 ("title", [
  (1, "This is ScaffoldWatch, an early warning tool for new synthetic opioids, now with an AI analyst.",
      "This is Scaffold Watch, an early warning tool for new synthetic opioids, now with an AI analyst."),
 ]),
 ("story", [
  (1, "A young man paid about thirty dollars for three pills sold as painkillers.", None),
  (2, "A courier delivered them. They held a nitazene, a very powerful opioid.", None),
  (3, "His mother gave two doses of naloxone. He did not survive.", None),
 ]),
 ("problem", [
  (1, "A news report counts over a quarter million American deaths from these drugs in five years.", None),
  (2, "Drug makers keep changing the chemicals, so warnings lag behind.", None),
 ]),
 ("idea", [
  (1, "But new versions often keep the same family core.", None),
  (2, "We screen for fentanyls, nitazenes and orphines.", None),
 ]),
 ("how", [
  (1, "A lab uploads a mass spectrum, a chart of a molecule's pieces.", None),
  (2, "One check looks for published fragment weights.", None),
  (3, "Another finds close relatives.", None),
  (4, "An AI analyst explains the result, and a person decides.", None),
 ]),
 ("app_screen", [
  (1, "Here is the app, with a real carfentanil spectrum, treated as unseen.", None),
  (2, "Both checks flag the fentanyl family, and a table shows why.", None),
 ]),
 ("app_analysis", [
  (1, "Further analysis writes up what was found, and what it does not show.", None),
  (2, "A chart compares it with every reference compound.", None),
 ]),
 ("app_ask", [
  (1, "You can ask questions in everyday words.", None),
  (2, "Ask how reliable it is, and tables and charts appear.", None),
 ]),
 ("rag", [
  (1, "With an OpenAI key, a language model searches the project documents: retrieval augmented generation.", None),
  (2, "It picks tables and charts, but code calculates every value in them.", None),
  (3, "The verdict comes from the screening code, not the AI.", None),
 ]),
 ("safeguards", [
  (1, "Numbers that don't appear in the data trigger a warning.", None),
  (2, "A filter refuses questions about making drugs or avoiding detection.", None),
  (3, "Without a key, it works offline, as shown here. The live OpenAI link is untested.", None),
 ]),
 ("fails", [
  (1, "The tool can fail. It misses this alfentanil sample.", None),
  (2, "And it wrongly links an insecticide to fentanyl.", None),
  (3, "No signal never means safe. Every flag needs lab confirmation.", None),
 ]),
 ("results", [
  (1, "On public spectra held back from rule design,", None),
  (2, "either check found seventy-one percent of fentanyl family spectra, with about one percent false alarms.", None),
  (3, "When both agreed, we saw no false alarms, but found only forty percent.", None),
  (4, "This test had only eight fentanyl compounds. Nitazene and orphine detection is still untested.", None),
 ]),
 ("tech", [
  (1, "It is built in Python, with a connector for assistants like Claude. Seventy-six tests pass.", None),
  (2, "We skip photo detection, since a photo cannot reveal a pill's contents. We design no molecules.", None),
 ]),
 ("people", [
  (1, "In an overdose, call emergency services and give naloxone.", None),
  (2, "No response after three minutes? Give another dose, and stay.", None),
  (3, "For help, call NACADA on 1192 in Kenya, or SAMHSA in the United States.",
      "For help, call NACADA on one, one, nine, two in Kenya, or SAMHSA in the United States."),
 ]),
 ("agencies", [
  (1, "Confirmed results can show agencies like the DEA what is appearing.", None),
  (2, "We plan to collect no names.", None),
 ]),
 ("kit", [
  (1, "A printable sample holder still needs a test print and approval.", None),
 ]),
 ("plan", [
  (1, "Next, a one year pilot with measured data and blind testing.", None),
  (2, "Our budget estimate is seventy-five thousand US dollars.", None),
 ]),
 ("close", [
  (1, "ScaffoldWatch cannot replace a lab. It can help decide what to check first.",
      "Scaffold Watch cannot replace a lab. It can help decide what to check first."),
  (2, "Partner with us, so the next warning arrives in time.", None),
 ]),
]
