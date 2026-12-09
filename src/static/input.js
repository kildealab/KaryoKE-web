// Drag and drop: a file dropped on a dashed box goes into that box's file input. Nothing is guessed from the file:
// the visitor chooses SDD/SDR and the kind of genome file, and RadiKaryo says so when a choice does not match the file.
function dropInto(box, input) {
  box.addEventListener('dragover', (event) => { event.preventDefault(); box.classList.add('over'); });
  box.addEventListener('dragleave', () => box.classList.remove('over'));
  box.addEventListener('drop', (event) => {
    event.preventDefault();
    box.classList.remove('over');
    if (event.dataTransfer.files.length) input.files = event.dataTransfer.files;
  });
}
dropInto(document.getElementById('drop'), document.getElementById('file'));
dropInto(document.getElementById('annotation-drop'), document.getElementById('annotation-file'));

// "User-defined" genome: show the panel for the cytoband/centromere file; hide it for the other genomes.
// (The server ignores that file unless "User-defined" is chosen, so a hidden file is never used.)
const annotation = document.getElementById('annotation');
function showAnnotation() {
  annotation.hidden = !document.querySelector('input[name=genome][value=user]').checked;
}
document.querySelectorAll('input[name=genome]').forEach((radio) => radio.addEventListener('change', showAnnotation));
showAnnotation();       // Browsers keep a chosen radio when the page is reloaded

// htmx ignores answers with an error status (for example 500 or 502), so without this the page would show nothing
// at all when the server fails. Show a short message in the result box instead.
function showServerError(text) {
  document.getElementById('result').innerHTML =
    '<article><header class="error"><strong>Could not draw the karyograms</strong></header><p>' + text + '</p></article>';
}
document.body.addEventListener('htmx:responseError', (event) =>
  showServerError('The server had a problem (error ' + event.detail.xhr.status + '). Please try again later, ' +
                  'or tell the site maintainer if it keeps happening.'));
document.body.addEventListener('htmx:sendError', () =>
  showServerError('Could not reach the server. Check your internet connection and try again.'));
