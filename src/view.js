/**
 * Which screen the state describes — one value instead of four flags that could disagree.
 * Pure on purpose: node --test covers every transition without a DOM.
 */
export function viewFor({ results, selected, favOnly }) {
  if (selected != null) return "detail";
  if (results) return results.length ? "results" : "empty";
  if (favOnly) return "favourites";
  return "index";
}
