#include "InteractionComponent.h"

#include "DialogueSubsystem.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "StoryInteractable.h"

UInteractionComponent::UInteractionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickInterval = 0.05f;
}

void UInteractionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (!bInputBound)
	{
		TryBindInput();
	}

	UObject* Now = FindInteractable();
	if (Now != Focused.Get())
	{
		Focused = Now;
		FText Prompt = Now ? IStoryInteractable::Execute_GetInteractPrompt(Now) : FText::GetEmpty();
		OnFocusChanged.Broadcast(Now, Prompt);
	}
}

void UInteractionComponent::TryBindInput()
{
	// The pawn's input component only exists once a player controller has possessed it, so this
	// is retried every tick until it succeeds.
	APawn* Pawn = Cast<APawn>(GetOwner());
	if (!Pawn)
	{
		return;
	}
	APlayerController* PC = Cast<APlayerController>(Pawn->GetController());
	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(Pawn->InputComponent);
	ULocalPlayer* LocalPlayer = PC ? PC->GetLocalPlayer() : nullptr;
	if (!Input || !LocalPlayer)
	{
		return;
	}
	UEnhancedInputLocalPlayerSubsystem* Subsystem = LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>();
	if (!Subsystem)
	{
		return;
	}

	InteractAction = NewObject<UInputAction>(this, TEXT("IA_StoryInteract"));
	InteractAction->ValueType = EInputActionValueType::Boolean;
	InteractContext = NewObject<UInputMappingContext>(this, TEXT("IMC_StoryInteract"));
	InteractContext->MapKey(InteractAction, InteractKey);
	InteractContext->MapKey(InteractAction, InteractGamepadKey);
	Subsystem->AddMappingContext(InteractContext, 1);
	Input->BindAction(InteractAction, ETriggerEvent::Started, this, &UInteractionComponent::TryInteract);
	bInputBound = true;
}

UObject* UInteractionComponent::FindInteractable() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const AController* Controller = Pawn ? Pawn->GetController() : nullptr;
	UWorld* World = GetWorld();
	if (!Controller || !World)
	{
		return nullptr;
	}

	FVector ViewLocation;
	FRotator ViewRotation;
	Controller->GetPlayerViewPoint(ViewLocation, ViewRotation);
	const FVector Dir = ViewRotation.Vector();

	// Start level with the pawn so a third-person camera boom does not eat the reach.
	const float Along = FVector::DotProduct(Pawn->GetActorLocation() - ViewLocation, Dir);
	const FVector Start = ViewLocation + Dir * FMath::Max(0.f, Along);
	const FVector End = Start + Dir * InteractDistance;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(StoryInteract), false, Pawn);
	FHitResult Hit;
	if (!World->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(10.f), Params))
	{
		return nullptr;
	}

	AActor* Actor = Hit.GetActor();
	if (!Actor)
	{
		return nullptr;
	}

	auto Usable = [this](UObject* Obj) -> bool
	{
		return Obj && Obj->GetClass()->ImplementsInterface(UStoryInteractable::StaticClass())
			&& IStoryInteractable::Execute_CanInteract(Obj, GetOwner());
	};

	if (Usable(Actor))
	{
		return Actor;
	}
	for (UActorComponent* Component : Actor->GetComponents())
	{
		if (Usable(Component))
		{
			return Component;
		}
	}
	return nullptr;
}

void UInteractionComponent::TryInteract()
{
	if (UGameInstance* GI = GetWorld() ? GetWorld()->GetGameInstance() : nullptr)
	{
		if (UDialogueSubsystem* Dialogue = GI->GetSubsystem<UDialogueSubsystem>())
		{
			if (Dialogue->IsActive())
			{
				if (!Dialogue->HasChoices())
				{
					Dialogue->Advance();
				}
				return;
			}
		}
	}

	if (UObject* Target = FindInteractable())
	{
		IStoryInteractable::Execute_Interact(Target, GetOwner());
	}
}
