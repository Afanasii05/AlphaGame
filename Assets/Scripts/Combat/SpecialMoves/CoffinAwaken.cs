using UnityEngine;
using System.Collections;
using UnityEngine.AI;
using Alpha.Enemies;
public class CoffinAwaken : MonoBehaviour
{
    [SerializeField] private float groundOffset=0.1f;
    [SerializeField] private float transitionDuration = 1f;
    [SerializeField] private Transform shackleSpwanPosition;
    [SerializeField]private GameObject shacklePrefab;
    [SerializeField] private ParticleSystem spawnVFX;
    [SerializeField] private NavMeshObstacle navObstacle;
    [SerializeField] private AnimationCurve riseCurve = new AnimationCurve(new Keyframe(0f, 0f), new Keyframe(0.75f, 1.06f), new Keyframe(1f, 1f));
    [SerializeField] private AnimationCurve sinkCurve = AnimationCurve.EaseInOut(0f, 0f, 1f, 1f);
    [SerializeField] private float jitter = 0.04f;
    [SerializeField] private float rumbleShake = 0.06f;
    [SerializeField] private float landShake = 0.25f;
    [SerializeField] private float lidShake = 0.12f;
    private CameraShake cameraShake;
    private BoxCollider cofCollider;
    private Vector3 target;
    private Vector3 start;
    private Rigidbody lid;
    private void Awake()
    {
        cofCollider = GetComponent<BoxCollider>();
        lid = GetComponentInChildren<Rigidbody>();
        cameraShake = Camera.main.GetComponent<CameraShake>();
    }
    void Start()
    {
        target = transform.position;
        start = target;
        start.y -= cofCollider.bounds.size.y + groundOffset;
        StartCoroutine(fullTransition());
    }
    IEnumerator fullTransition()
    {
        Instantiate(spawnVFX, target, transform.rotation);
        shakeCamera(rumbleShake, transitionDuration);
        yield return StartCoroutine(moveFromToPos(start, target, riseCurve));
        shakeCamera(landShake, 0.3f);
        GameObject shackle = Instantiate(shacklePrefab, shackleSpwanPosition.position, shackleSpwanPosition.rotation);
        EnemyAI enemyAI = shackle.GetComponent<EnemyAI>();
        enemyAI.enabled = false;
        yield return new WaitForSeconds(1.0f);
        DropLid();
        shakeCamera(lidShake, 0.2f);
        yield return new WaitForSeconds(1.0f);
        yield return StartCoroutine(walkOut(shackleSpwanPosition.position + transform.forward *3f, enemyAI));
        enemyAI.enabled = true;
        navObstacle.enabled = true;
        enemyAI.Aggro();
        yield return new WaitForSeconds(1.0f);
        Instantiate(spawnVFX, target, transform.rotation);
        shakeCamera(rumbleShake, transitionDuration);
        yield return StartCoroutine(moveFromToPos(target, start, sinkCurve));
        yield return new WaitForSeconds(0.2f);
        Destroy(gameObject);
    }
    IEnumerator moveFromToPos(Vector3 initial, Vector3 finalPos, AnimationCurve curve)
    {

        float elapsedTime = 0f;
        while (elapsedTime < transitionDuration)
        {
            float t = curve.Evaluate(elapsedTime / transitionDuration);
            transform.position = Vector3.LerpUnclamped(initial, finalPos, t) + randomJitter();
            elapsedTime += Time.deltaTime;
            yield return null;
        }
        transform.position = finalPos;
    }
    IEnumerator walkOut(Vector3 targetPosition, EnemyAI enemyAI)
    {
        NavMeshAgent agent = enemyAI.agent;
        Animator animator = enemyAI.GetComponentInChildren<Animator>();
        agent.isStopped = false;
        agent.SetDestination(targetPosition);
        float time = 0f;
        while (time < 3f && !reachedDestination(agent))
        {
            animator.SetFloat("Speed", agent.velocity.magnitude);
            time += Time.deltaTime;
            yield return null;
        }
    }

    bool reachedDestination(NavMeshAgent agent)
    {
        if (agent.pathPending)
            return false;
        return agent.remainingDistance <= agent.stoppingDistance + 0.1f;
    }
    Vector3 randomJitter()
    {
        Vector3 offset = Random.insideUnitSphere * jitter;
        offset.y = 0f;
        return offset;
    }
    void shakeCamera(float strength, float duration)
    {
        if (cameraShake != null)
            cameraShake.Shake(strength, duration);
    }
    void DropLid()
    {
        lid.isKinematic = false;
        lid.AddForce(transform.forward * 5f, ForceMode.Impulse);
    }
}
