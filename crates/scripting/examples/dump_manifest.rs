use psd_scripting::ScriptingAggregate;
fn main() {
    let path = std::env::args().nth(1).unwrap();
    let container = psd_scripting::ScriptingContainer::new();
    let req = psd_scripting::ScriptingRequestVO::orchestrate(
        psd_shared::taxonomy_path_vo::PsdFilePathVO::new(path),
    );
    let resp = container.orchestrator().execute(req).unwrap();
    let manifest_path = resp.manifest_path.unwrap();
    println!("{}", std::fs::read_to_string(&manifest_path.value).unwrap());
}
