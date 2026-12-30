<?php
// Only run inside the isolated, synthetic install created by scripts/moodle-reference.
define('CLI_SCRIPT', true);
require '/app/config.php';
require_once $CFG->dirroot . '/course/lib.php';
require_once $CFG->dirroot . '/user/lib.php';

if ((string)$CFG->version !== '2026100502.02' || $CFG->prefix !== 'ref_') {
    throw new RuntimeException('Unexpected Moodle profile');
}
\core\session\manager::set_user(get_admin());
$course = create_course((object)['fullname' => 'W1', 'shortname' => 'W1', 'category' => 1]);
$user = user_create_user((object)[
    'username' => 'w1student', 'firstname' => 'Test', 'lastname' => 'Student',
    'email' => 'student@example.invalid', 'confirmed' => 1, 'auth' => 'nologin',
], false);
$instance = $DB->get_record('enrol', ['courseid' => $course->id, 'enrol' => 'manual'], '*', MUST_EXIST);
$plugin = enrol_get_plugin('manual');
$plugin->enrol_user($instance, $user, null, 0, 0, ENROL_USER_ACTIVE);
$plugin->enrol_user($instance, $user, null, 0, 0, ENROL_USER_ACTIVE);
$pair = ['enrolid' => $instance->id, 'userid' => $user];
if ($DB->count_records('user_enrolments', $pair) !== 1) {
    throw new RuntimeException('Duplicate pair');
}
$check = function (bool $expected) use ($course, $user) {
    if ((enrol_get_enrolment_end($course->id, $user) !== false) !== $expected) {
        throw new RuntimeException('Unexpected membership');
    }
};
$check(true);
$DB->set_field('user_enrolments', 'status', ENROL_USER_SUSPENDED, $pair);
$check(false);
$second = clone $instance;
unset($second->id);
$second->enrol = 'self';
$second->status = ENROL_INSTANCE_ENABLED;
$second->id = $DB->insert_record('enrol', $second);
$other = ['enrolid' => $second->id, 'userid' => $user];
$DB->insert_record('user_enrolments', $other + ['timeend' => 0, 'modifierid' => get_admin()->id]);
$check(true);
$DB->set_field('user_enrolments', 'timeend', time() - 1, $other);
$check(false);
$DB->set_field('user_enrolments', 'timeend', 0, $other);
$DB->set_field('enrol', 'status', ENROL_INSTANCE_DISABLED, ['id' => $second->id]);
$check(false);
echo "PASS Moodle $CFG->version: duplicate, suspension, independent instance, expiry, disabled instance\n";
