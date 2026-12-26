const field = document.getElementById("filter")
const category = document.getElementById("category")
const count = document.getElementById("count")
const groups = Array.from(document.querySelectorAll(".group"), section => ({
  section,
  name: section.querySelector("h2").textContent,
  rows: Array.from(section.querySelectorAll("li"), row => ({
    row, index: row.innerText.toLowerCase().replace(/\s+/g, " ")
  }))
}))
function render() {
  const words = field.value.trim().toLowerCase().replace(/^\//, "").split(/\s+/)
  let total = 0
  for (const { section, name, rows } of groups) {
    let visible = 0
    for (const { row, index } of rows) {
      row.hidden = Boolean(category.value && category.value !== name) ||
        !words.every(word => index.includes(word) || name.toLowerCase().includes(word))
      if (!row.hidden) visible++
    }
    section.hidden = !visible
    total += visible
  }
  count.textContent = total ? total + (total === 1 ? " command" : " commands") : "No matches. Try another category or reset your search."
}
field.oninput = category.onchange = render
document.getElementById("clear").onclick = () => {
  field.value = category.value = ""
  render()
  field.focus()
}
document.addEventListener("click", async event => {
  const cmd = event.target.dataset.copy
  if (!cmd) return
  try {
    await navigator.clipboard.writeText(cmd)
    count.textContent = "Copied " + cmd
  } catch {
    window.prompt("Copy this command", cmd)
  }
})
render()
