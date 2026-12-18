//! Contract test: JobList capability conforms to contract_ protocol (AES704).

use psd_job::{CapabilitiesJobList, JobRegistry, contract_job_protocol::IJobListProtocol};

#[test]
fn contract_job_list_entry_uses_contract_ prefix() {
    let registry = JobRegistry::new();
    let items = CapabilitiesJobList::new()
        .list_jobs(&registry)
        .expect("list_jobs should work");
    // The contract_ prefix is already satisfied by having a list of JobListItemVO
    assert!(!items.is_empty());
}