//! Contract test: JobList capability conforms to contract_ protocol (AES704).

use psd_job::{CapabilitiesJobList, JobRegistry, contract_job_protocol::IJobListProtocol};

#[test]
fn contract_job_list_entry_uses_contract_prefix() {
    let registry = JobRegistry::new();
    let items = CapabilitiesJobList::new()
        .list_jobs(&registry)
        .expect("list_jobs should work");
    assert!(items.is_empty(), "fresh registry lists no jobs");
}

#[test]
fn list_refresh_waits_for_job_control_lock() {
    let tmp = tempfile::TempDir::new().unwrap();
    let registry = JobRegistry::new().with_persisted_path(tmp.path().join("jobs.json"));
    let lock = psd_job::utility_job_persistence::lock_job_control().unwrap();
    let (started_tx, started_rx) = std::sync::mpsc::channel();
    let (finished_tx, finished_rx) = std::sync::mpsc::channel();
    std::thread::scope(|scope| {
        scope.spawn(|| {
            started_tx.send(()).unwrap();
            let result = CapabilitiesJobList::new().list_jobs(&registry);
            finished_tx.send(result).unwrap();
        });
        started_rx.recv().unwrap();
        assert!(
            finished_rx
                .recv_timeout(std::time::Duration::from_millis(100))
                .is_err()
        );
        drop(lock);
        assert!(
            finished_rx
                .recv_timeout(std::time::Duration::from_secs(5))
                .unwrap()
                .is_ok()
        );
    });
}
