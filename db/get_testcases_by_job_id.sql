CREATE OR REPLACE FUNCTION get_testcases_by_job_id(job_id benchmark_description.job_id % TYPE)
RETURNS SETOF testcase
AS $$
    SELECT *
    FROM testcase
    WHERE hash IN
            (SELECT testcase_hash
                FROM benchmark_values
                WHERE benchmark_description_id=job_id)
$$ LANGUAGE SQL;