<?php
// Only run inside the isolated, synthetic install created by scripts/moodle-reference.
define('CLI_SCRIPT', true);
require '/app/config.php';
require_once $CFG->dirroot . '/course/lib.php';
require_once $CFG->dirroot . '/user/lib.php';

if ((string)$CFG->version !== '2026100502.02' || $CFG->prefix !== 'ref_') {
    throw new RuntimeException('Unexpected Moodle profile');
}

$mode = $argv[1] ?? '';
if ($mode === 'prepare') {
    \core\session\manager::set_user(get_admin());
    $course = $DB->get_record('course', ['shortname' => 'W1'], '*', MUST_EXIST);
    $instance = $DB->get_record('enrol', ['courseid' => $course->id, 'enrol' => 'manual'], '*', MUST_EXIST);
    $userid = user_create_user((object)[
        'username' => 'bloodstudent',
        'firstname' => 'Blood',
        'lastname' => 'Student',
        'email' => 'bloodstudent@example.invalid',
        'confirmed' => 1,
        'auth' => 'nologin',
    ], false);
    if (enrol_get_enrolment_end($course->id, $userid) !== false) {
        throw new RuntimeException('bloodstudent unexpectedly already enrolled');
    }
    $admin = get_admin();
    $now = time();
    echo "{$course->id} {$instance->id} {$userid} {$admin->id} {$now}\n";
} elseif ($mode === 'verify') {
    $courseid = (int)($argv[2] ?? 0);
    $enrolid = (int)($argv[3] ?? 0);
    $userid = (int)($argv[4] ?? 0);
    if ($courseid <= 0 || $enrolid <= 0 || $userid <= 0) {
        throw new RuntimeException('Missing verify arguments');
    }
    $pair = ['enrolid' => $enrolid, 'userid' => $userid];
    if ($DB->count_records('user_enrolments', $pair) !== 1) {
        throw new RuntimeException('Expected exactly 1 user_enrolments row from Blood');
    }
    $row = $DB->get_record('user_enrolments', $pair, '*', MUST_EXIST);
    if ((int)$row->status !== ENROL_USER_ACTIVE || (int)$row->timeend !== 0) {
        throw new RuntimeException('Unexpected user_enrolments fields written by Blood');
    }
    if (enrol_get_enrolment_end($courseid, $userid) === false) {
        throw new RuntimeException('Moodle enrol_get_enrolment_end did not see Blood write as active');
    }
    echo "PASS Moodle readback of Blood enrolment write (course={$courseid}, enrol={$enrolid}, user={$userid})\n";
} else {
    throw new RuntimeException("Unknown interop mode: {$mode}");
}
