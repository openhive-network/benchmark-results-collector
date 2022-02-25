CREATE OR REPLACE FUNCTION remove_benchmark_and_measurements_by_job_id(p_job_id benchmark_description.job_id % TYPE)
RETURNS BIGINT
AS $$
    DELETE FROM benchmark_values
    WHERE benchmark_description_id = p_job_id;

    DELETE FROM benchmark_description
    WHERE job_id = p_job_id
	RETURNING job_id;
$$ LANGUAGE SQL;